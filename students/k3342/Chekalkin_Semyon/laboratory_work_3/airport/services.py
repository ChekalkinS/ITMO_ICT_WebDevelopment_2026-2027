from collections import Counter

from rest_framework.exceptions import ValidationError

from . import models


def change_airport_owner(airline_id):
    airlines = {
        airline.pk: airline
        for airline in models.Airline.objects.select_for_update().order_by("pk")
    }
    airline = airlines.get(airline_id)
    if airline is None:
        raise models.Airline.DoesNotExist

    if not airline.is_airport_owner:
        models.Airline.objects.filter(is_airport_owner=True).update(is_airport_owner=False)
        airline.is_airport_owner = True
        airline.save(update_fields=["is_airport_owner"])
    return airline


def save_aircraft(serializer):
    aircraft = serializer.instance
    capacity = serializer.validated_data.get("seat_capacity")
    if aircraft is not None and capacity is not None and capacity < aircraft.seat_capacity:
        if aircraft.flights.filter(tickets_sold__gt=capacity).exists():
            raise ValidationError({"seat_capacity": "Вместимость меньше числа билетов на одном из рейсов."})
    return serializer.save()


def validate_stop_schedule(departure_at, arrival_at, stops):
    previous_departure = departure_at
    for stop in stops:
        if not previous_departure < stop.arrival_at < stop.departure_at < arrival_at:
            raise ValidationError({
                "transit_stops": "Посадки должны идти по порядку внутри интервала рейса.",
            })
        previous_departure = stop.departure_at


def save_flight(serializer):
    flight = serializer.instance or models.Flight()
    data = serializer.validated_data

    aircraft_id = data["aircraft"].pk if "aircraft" in data else flight.aircraft_id
    aircraft = models.Aircraft.objects.select_for_update().filter(pk=aircraft_id).first()
    if aircraft is None:
        raise ValidationError({"aircraft": "Борт больше не существует."})
    if data.get("tickets_sold", flight.tickets_sold) > aircraft.seat_capacity:
        raise ValidationError({"tickets_sold": "Число билетов превышает вместимость борта."})

    if flight.pk is not None and ("departure_at" in data or "arrival_at" in data):
        validate_stop_schedule(
            data.get("departure_at", flight.departure_at),
            data.get("arrival_at", flight.arrival_at),
            flight.transit_stops.all(),
        )

    replace_assignments = flight.pk is None or (
        "crew" in data
        and (data["crew"].pk != flight.crew_id or not flight.crew_assignments.exists())
    )
    flight = serializer.save()
    if replace_assignments:
        roles = list(flight.crew.memberships.values_list("employee_id", "role"))
        flight.crew_assignments.all().delete()
        models.FlightCrewAssignment.objects.bulk_create([
            models.FlightCrewAssignment(flight=flight, employee_id=employee_id, role=role)
            for employee_id, role in roles
        ])
    return flight


def save_transit_stop(serializer):
    stop = serializer.instance or models.TransitStop()
    data = serializer.validated_data

    flight_id = data["flight"].pk if "flight" in data else stop.flight_id
    flight_ids = {flight_id, stop.flight_id} - {None}
    flights = {
        flight.pk: flight
        for flight in models.Flight.objects.select_for_update().filter(pk__in=flight_ids).order_by("pk")
    }
    flight = flights.get(flight_id)
    if flight is None:
        raise ValidationError({"flight": "Рейс больше не существует."})

    proposed_stop = models.TransitStop(
        sequence_number=data.get("sequence_number", stop.sequence_number),
        arrival_at=data.get("arrival_at", stop.arrival_at),
        departure_at=data.get("departure_at", stop.departure_at),
    )
    stops = list(flight.transit_stops.exclude(pk=stop.pk))
    stops.append(proposed_stop)
    stops.sort(key=lambda item: item.sequence_number)
    validate_stop_schedule(flight.departure_at, flight.arrival_at, stops)
    return serializer.save()


def crew_is_ready(assignments):
    assignments = list(assignments)
    roles = Counter(assignment.role for assignment in assignments)
    return (
        roles[models.CrewRole.CAPTAIN] == 1
        and roles[models.CrewRole.FIRST_OFFICER] == 1
        and roles[models.CrewRole.NAVIGATOR] == 1
        and roles[models.CrewRole.FLIGHT_ATTENDANT] >= 1
        and all(
            assignment.clearance_status == models.ClearanceStatus.CLEARED
            for assignment in assignments
        )
    )
