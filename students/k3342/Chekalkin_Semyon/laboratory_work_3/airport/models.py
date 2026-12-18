from datetime import date

from django.db import models
from django.db.models import F, Q


class CrewRole(models.TextChoices):
    CAPTAIN = "captain", "Командир"
    FIRST_OFFICER = "first_officer", "Второй пилот"
    NAVIGATOR = "navigator", "Штурман"
    FLIGHT_ATTENDANT = "flight_attendant", "Бортпроводник"


class ClearanceStatus(models.TextChoices):
    PENDING = "pending", "Ожидает решения"
    CLEARED = "cleared", "Допущен"
    DENIED = "denied", "Не допущен"


class Airline(models.Model):
    name = models.CharField(max_length=150)
    is_airport_owner = models.BooleanField(default=False, db_default=False)
    employees = models.ManyToManyField(
        "Employee", through="Employment", related_name="airlines", blank=True
    )

    class Meta:
        db_table = "airline"
        constraints = [
            models.UniqueConstraint(
                fields=["is_airport_owner"],
                condition=Q(is_airport_owner=True),
                name="airline_single_airport_owner",
            ),
        ]

    def __str__(self):
        return self.name


class AircraftModel(models.Model):
    manufacturer = models.CharField(max_length=100)
    model_name = models.CharField(max_length=80)
    description = models.TextField()

    class Meta:
        db_table = "aircraft_model"
        constraints = [
            models.UniqueConstraint(
                fields=["manufacturer", "model_name"],
                name="aircraft_model_manufacturer_name_unique",
            ),
        ]

    def __str__(self):
        return f"{self.manufacturer} {self.model_name}"


class Aircraft(models.Model):
    airline = models.ForeignKey(Airline, on_delete=models.PROTECT, related_name="aircraft")
    aircraft_model = models.ForeignKey(
        AircraftModel, on_delete=models.PROTECT, related_name="aircraft"
    )
    registration_number = models.CharField(max_length=20, unique=True)
    seat_capacity = models.IntegerField()
    cruise_speed_kmh = models.IntegerField()
    is_under_repair = models.BooleanField(default=False, db_default=False)

    class Meta:
        db_table = "aircraft"
        constraints = [
            models.CheckConstraint(
                condition=Q(seat_capacity__gt=0), name="aircraft_seat_capacity_positive"
            ),
            models.CheckConstraint(
                condition=Q(cruise_speed_kmh__gt=0), name="aircraft_cruise_speed_positive"
            ),
        ]

    def __str__(self):
        return self.registration_number


class Airport(models.Model):
    name = models.CharField(max_length=150)
    city = models.CharField(max_length=120)
    country = models.CharField(max_length=100)

    class Meta:
        db_table = "airport"

    def __str__(self):
        return self.name


class Route(models.Model):
    origin_airport = models.ForeignKey(
        Airport, on_delete=models.PROTECT, related_name="outgoing_routes"
    )
    destination_airport = models.ForeignKey(
        Airport, on_delete=models.PROTECT, related_name="incoming_routes"
    )

    class Meta:
        db_table = "route"
        constraints = [
            models.UniqueConstraint(
                fields=["origin_airport", "destination_airport"],
                name="route_direction_unique",
            ),
            models.CheckConstraint(
                condition=~Q(origin_airport=F("destination_airport")),
                name="route_airports_differ",
            ),
        ]


class Employee(models.Model):
    last_name = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    patronymic = models.CharField(max_length=100, blank=True, null=True)
    birth_date = models.DateField()
    education = models.TextField()
    work_experience_months = models.IntegerField()
    passport_country = models.CharField(max_length=100)
    passport_series = models.CharField(max_length=32, blank=True, null=True)
    passport_number = models.CharField(max_length=32)

    class Meta:
        db_table = "employee"
        constraints = [
            models.CheckConstraint(
                condition=Q(work_experience_months__gte=0),
                name="employee_experience_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.last_name} {self.first_name}"

    def age_on(self, on_date: date) -> int:
        birthday_passed = (on_date.month, on_date.day) >= (
            self.birth_date.month, self.birth_date.day
        )
        return on_date.year - self.birth_date.year - int(not birthday_passed)


class Employment(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="employments")
    airline = models.ForeignKey(Airline, on_delete=models.PROTECT, related_name="employments")
    hired_on = models.DateField()
    ended_on = models.DateField(blank=True, null=True)

    class Meta:
        db_table = "employment"
        constraints = [
            models.CheckConstraint(
                condition=Q(ended_on__isnull=True) | Q(ended_on__gte=F("hired_on")),
                name="employment_dates_ordered",
            ),
        ]


class Crew(models.Model):
    name = models.CharField(max_length=100)
    members = models.ManyToManyField(
        Employee, through="CrewMembership", related_name="crews", blank=True
    )

    class Meta:
        db_table = "crew"

    def __str__(self):
        return self.name


class CrewMembership(models.Model):
    crew = models.ForeignKey(Crew, on_delete=models.PROTECT, related_name="memberships")
    employee = models.ForeignKey(
        Employee, on_delete=models.PROTECT, related_name="crew_memberships"
    )
    role = models.CharField(max_length=16, choices=CrewRole.choices)

    class Meta:
        db_table = "crew_membership"
        constraints = [
            models.UniqueConstraint(
                fields=["crew", "employee"], name="crew_membership_employee_unique"
            ),
            models.CheckConstraint(
                condition=Q(role__in=CrewRole.values), name="crew_membership_valid_role"
            ),
        ]


class Flight(models.Model):
    route = models.ForeignKey(Route, on_delete=models.PROTECT, related_name="flights")
    aircraft = models.ForeignKey(Aircraft, on_delete=models.PROTECT, related_name="flights")
    crew = models.ForeignKey(Crew, on_delete=models.PROTECT, related_name="flights")
    flight_number = models.CharField(max_length=16)
    distance_km = models.DecimalField(max_digits=9, decimal_places=2)
    departure_at = models.DateTimeField()
    arrival_at = models.DateTimeField()
    tickets_sold = models.IntegerField(default=0, db_default=0)
    crew_members = models.ManyToManyField(
        Employee, through="FlightCrewAssignment", related_name="assigned_flights", blank=True
    )

    class Meta:
        db_table = "flight"
        constraints = [
            models.CheckConstraint(
                condition=Q(distance_km__gt=0), name="flight_distance_positive"
            ),
            models.CheckConstraint(
                condition=Q(tickets_sold__gte=0), name="flight_tickets_sold_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(arrival_at__gt=F("departure_at")), name="flight_times_ordered"
            ),
        ]

    def __str__(self):
        return f"{self.flight_number} ({self.departure_at})"


class TransitStop(models.Model):
    flight = models.ForeignKey(Flight, on_delete=models.PROTECT, related_name="transit_stops")
    airport = models.ForeignKey(Airport, on_delete=models.PROTECT, related_name="transit_stops")
    sequence_number = models.IntegerField()
    arrival_at = models.DateTimeField()
    departure_at = models.DateTimeField()

    class Meta:
        db_table = "transit_stop"
        ordering = ["flight", "sequence_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["flight", "sequence_number"], name="transit_stop_sequence_unique"
            ),
            models.CheckConstraint(
                condition=Q(sequence_number__gte=1), name="transit_stop_sequence_positive"
            ),
            models.CheckConstraint(
                condition=Q(departure_at__gt=F("arrival_at")), name="transit_stop_times_ordered"
            ),
        ]


class FlightCrewAssignment(models.Model):
    flight = models.ForeignKey(
        Flight, on_delete=models.PROTECT, related_name="crew_assignments"
    )
    employee = models.ForeignKey(
        Employee, on_delete=models.PROTECT, related_name="flight_assignments"
    )
    role = models.CharField(max_length=16, choices=CrewRole.choices)
    clearance_status = models.CharField(
        max_length=7,
        choices=ClearanceStatus.choices,
        default=ClearanceStatus.PENDING,
        db_default=ClearanceStatus.PENDING,
    )

    class Meta:
        db_table = "flight_crew_assignment"
        constraints = [
            models.UniqueConstraint(
                fields=["flight", "employee"], name="flight_crew_assignment_employee_unique"
            ),
            models.CheckConstraint(
                condition=Q(role__in=CrewRole.values), name="flight_crew_assignment_valid_role"
            ),
            models.CheckConstraint(
                condition=Q(clearance_status__in=ClearanceStatus.values),
                name="flight_crew_assignment_valid_clearance",
            ),
        ]
