from copy import copy
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from . import models, services


class AirportModelSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        instance = copy(self.instance) if self.instance is not None else self.Meta.model()
        for field, value in attrs.items():
            setattr(instance, field, value)

        try:
            instance.validate_constraints()
        except DjangoValidationError as error:
            details = error.message_dict
            if "__all__" in details:
                details["non_field_errors"] = details.pop("__all__")
            raise serializers.ValidationError(details) from error
        return attrs


class AirlineSerializer(AirportModelSerializer):
    class Meta:
        model = models.Airline
        fields = ("id", "name", "is_airport_owner")


class AircraftModelSerializer(AirportModelSerializer):
    class Meta:
        model = models.AircraftModel
        fields = ("id", "manufacturer", "model_name", "description")


class AircraftSerializer(AirportModelSerializer):
    class Meta:
        model = models.Aircraft
        fields = (
            "id", "airline", "aircraft_model", "registration_number",
            "seat_capacity", "cruise_speed_kmh", "is_under_repair",
        )


class AirportSerializer(AirportModelSerializer):
    class Meta:
        model = models.Airport
        fields = ("id", "name", "city", "country")


class RouteSerializer(AirportModelSerializer):
    class Meta:
        model = models.Route
        fields = ("id", "origin_airport", "destination_airport")


class EmployeeNameSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Employee
        fields = ("id", "last_name", "first_name", "patronymic")


class EmployeeSerializer(AirportModelSerializer):
    class Meta:
        model = models.Employee
        fields = (
            "id", "last_name", "first_name", "patronymic", "birth_date",
            "education", "work_experience_months", "passport_country",
            "passport_series", "passport_number",
        )


class EmploymentSerializer(AirportModelSerializer):
    class Meta:
        model = models.Employment
        fields = ("id", "employee", "airline", "hired_on", "ended_on")


class CrewSerializer(AirportModelSerializer):
    class Meta:
        model = models.Crew
        fields = ("id", "name")


class CrewMembershipSerializer(AirportModelSerializer):
    class Meta:
        model = models.CrewMembership
        fields = ("id", "crew", "employee", "role")


class CrewMemberSerializer(serializers.ModelSerializer):
    employee = EmployeeNameSerializer(read_only=True)

    class Meta:
        model = models.CrewMembership
        fields = ("employee", "role")


class CrewDetailSerializer(CrewSerializer):
    members = CrewMemberSerializer(source="memberships", many=True, read_only=True)

    class Meta(CrewSerializer.Meta):
        fields = CrewSerializer.Meta.fields + ("members",)


class FlightSerializer(AirportModelSerializer):
    class Meta:
        model = models.Flight
        fields = (
            "id", "route", "aircraft", "crew", "flight_number",
            "distance_km", "departure_at", "arrival_at", "tickets_sold",
        )


class TransitStopSerializer(AirportModelSerializer):
    class Meta:
        model = models.TransitStop
        fields = ("id", "flight", "airport", "sequence_number", "arrival_at", "departure_at")


class FlightDetailSerializer(FlightSerializer):
    transit_stops = TransitStopSerializer(many=True, read_only=True)
    crew_ready = serializers.SerializerMethodField()

    class Meta(FlightSerializer.Meta):
        fields = FlightSerializer.Meta.fields + ("transit_stops", "crew_ready")

    def get_crew_ready(self, flight):
        return services.crew_is_ready(flight.crew_assignments.all())


class FlightCrewAssignmentSerializer(AirportModelSerializer):
    class Meta:
        model = models.FlightCrewAssignment
        fields = ("id", "flight", "employee", "role", "clearance_status")
        read_only_fields = ("flight", "employee", "role")


class OccupancyThresholdSerializer(serializers.Serializer):
    threshold = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=Decimal("0"),
        max_value=Decimal("100"),
    )


class EmployeeCountQuerySerializer(serializers.Serializer):
    date = serializers.DateField(default=timezone.localdate)


class TopAircraftModelSerializer(serializers.ModelSerializer):
    flight_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = models.AircraftModel
        fields = ("id", "manufacturer", "model_name", "flight_count")


class FleetModelSerializer(AircraftModelSerializer):
    aircraft_count = serializers.IntegerField(read_only=True)

    class Meta(AircraftModelSerializer.Meta):
        fields = AircraftModelSerializer.Meta.fields + ("aircraft_count",)
