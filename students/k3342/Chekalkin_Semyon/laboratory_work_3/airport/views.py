from contextlib import contextmanager

from django.db import IntegrityError, transaction
from django.db.models import BigIntegerField, Count, Exists, F, OuterRef, Prefetch, Q, Window
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Cast, DenseRank
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from . import models, serializers, services


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Операция конфликтует с текущими данными."
    default_code = "conflict"


@contextmanager
def write_transaction():
    try:
        with transaction.atomic():
            yield
    except ProtectedError as error:
        raise Conflict("Запись используется другими объектами.") from error
    except IntegrityError as error:
        raise Conflict() from error


class LockedUpdatesMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action in ("update", "partial_update", "destroy"):
            return queryset.select_for_update()
        return queryset

    def update(self, request, *args, **kwargs):
        with write_transaction():
            return super().update(request, *args, **kwargs)


class AirportCRUDViewSet(LockedUpdatesMixin, viewsets.ModelViewSet):
    def perform_create(self, serializer):
        self.save_checked(serializer)

    def perform_update(self, serializer):
        self.save_checked(serializer)

    def save_checked(self, serializer):
        with write_transaction():
            self.save_object(serializer)

    def save_object(self, serializer):
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        with write_transaction():
            return super().destroy(request, *args, **kwargs)


class AirlineViewSet(AirportCRUDViewSet):
    queryset = models.Airline.objects.order_by("pk")
    serializer_class = serializers.AirlineSerializer

    def save_object(self, serializer):
        if (
            serializer.instance is not None
            and serializer.instance.is_airport_owner
            and serializer.validated_data.get("is_airport_owner") is False
        ):
            raise Conflict("Сначала передайте владение другой авиакомпании.")
        super().save_object(serializer)

    def perform_destroy(self, instance):
        if instance.is_airport_owner:
            raise Conflict("Сначала передайте владение другой авиакомпании.")
        super().perform_destroy(instance)

    @action(detail=True, methods=["post"], url_path="set-owner")
    def set_owner(self, request, pk=None):
        airline_id = self.get_object().pk
        try:
            with write_transaction():
                airline = services.change_airport_owner(airline_id)
        except models.Airline.DoesNotExist as error:
            raise NotFound() from error
        return Response(self.get_serializer(airline).data)

    @action(detail=True, methods=["get"], url_path="employee-count")
    def employee_count(self, request, pk=None):
        airline = self.get_object()
        query = serializers.EmployeeCountQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        on_date = query.validated_data["date"]
        count = airline.employments.filter(
            Q(ended_on__isnull=True) | Q(ended_on__gte=on_date),
            hired_on__lte=on_date,
        ).values("employee_id").distinct().count()
        return Response({"airline_id": airline.pk, "date": on_date.isoformat(), "employee_count": count})


class AircraftModelViewSet(AirportCRUDViewSet):
    queryset = models.AircraftModel.objects.order_by("pk")
    serializer_class = serializers.AircraftModelSerializer


class AircraftViewSet(AirportCRUDViewSet):
    queryset = models.Aircraft.objects.order_by("pk")
    serializer_class = serializers.AircraftSerializer

    def save_object(self, serializer):
        services.save_aircraft(serializer)

    @action(detail=False, methods=["get"], url_path="repair-count")
    def repair_count(self, request):
        count = self.get_queryset().filter(is_under_repair=True).count()
        return Response({"repair_count": count})


class AirportViewSet(AirportCRUDViewSet):
    queryset = models.Airport.objects.order_by("pk")
    serializer_class = serializers.AirportSerializer


class RouteViewSet(AirportCRUDViewSet):
    queryset = models.Route.objects.order_by("pk")
    serializer_class = serializers.RouteSerializer

    @action(detail=True, methods=["get"], url_path="top-models")
    def top_models(self, request, pk=None):
        route = self.get_object()
        leaders = (
            models.AircraftModel.objects.filter(aircraft__flights__route=route)
            .annotate(flight_count=Count("aircraft__flights"))
            .annotate(rank=Window(DenseRank(), order_by=F("flight_count").desc()))
            .filter(rank=1)
            .order_by("manufacturer", "model_name", "pk")
        )
        return Response(serializers.TopAircraftModelSerializer(leaders, many=True).data)

    @action(detail=False, methods=["get"], url_path="under-occupied")
    def under_occupied(self, request):
        query = serializers.OccupancyThresholdSerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        scale = 10 ** query.fields["threshold"].decimal_places
        threshold_units = int(query.validated_data["threshold"] * scale)
        # Cross multiplication keeps the strict comparison exact without dividing.
        eligible_flights = models.Flight.objects.filter(route_id=OuterRef("pk")).alias(
            sold_scaled=Cast("tickets_sold", BigIntegerField()) * (100 * scale),
            capacity_scaled=Cast("aircraft__seat_capacity", BigIntegerField()) * threshold_units,
        ).filter(sold_scaled__lt=F("capacity_scaled"))
        routes = self.get_queryset().filter(Exists(eligible_flights))
        return Response(self.get_serializer(routes, many=True).data)


class EmployeeViewSet(AirportCRUDViewSet):
    queryset = models.Employee.objects.order_by("pk")
    serializer_class = serializers.EmployeeSerializer


class EmploymentViewSet(AirportCRUDViewSet):
    queryset = models.Employment.objects.order_by("pk")
    serializer_class = serializers.EmploymentSerializer


class CrewViewSet(AirportCRUDViewSet):
    queryset = models.Crew.objects.order_by("pk")
    serializer_class = serializers.CrewSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "retrieve":
            memberships = models.CrewMembership.objects.select_related("employee").order_by("pk")
            return queryset.prefetch_related(Prefetch("memberships", queryset=memberships))
        return queryset

    def get_serializer_class(self):
        if self.action == "retrieve":
            return serializers.CrewDetailSerializer
        return super().get_serializer_class()


class CrewMembershipViewSet(AirportCRUDViewSet):
    queryset = models.CrewMembership.objects.order_by("pk")
    serializer_class = serializers.CrewMembershipSerializer


class FlightViewSet(AirportCRUDViewSet):
    queryset = models.Flight.objects.order_by("pk")
    serializer_class = serializers.FlightSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "retrieve":
            return queryset.prefetch_related("transit_stops", "crew_assignments")
        if self.action == "free_seats":
            return queryset.select_related("aircraft")
        return queryset

    def get_serializer_class(self):
        if self.action == "retrieve":
            return serializers.FlightDetailSerializer
        return super().get_serializer_class()

    def save_object(self, serializer):
        services.save_flight(serializer)

    @action(detail=True, methods=["get"], url_path="free-seats")
    def free_seats(self, request, pk=None):
        flight = self.get_object()
        capacity = flight.aircraft.seat_capacity
        free_seats = capacity - flight.tickets_sold
        return Response({
            "flight_id": flight.pk,
            "seat_capacity": capacity,
            "tickets_sold": flight.tickets_sold,
            "free_seats": free_seats,
            "has_free_seats": free_seats > 0,
        })


class TransitStopViewSet(AirportCRUDViewSet):
    queryset = models.TransitStop.objects.all()
    serializer_class = serializers.TransitStopSerializer

    def save_object(self, serializer):
        services.save_transit_stop(serializer)


class FlightCrewAssignmentViewSet(
    LockedUpdatesMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = models.FlightCrewAssignment.objects.order_by("pk")
    serializer_class = serializers.FlightCrewAssignmentSerializer
    http_method_names = ["get", "patch", "head", "options"]


class OwnerFleetReportView(APIView):
    def get(self, request):
        owner = models.Airline.objects.filter(is_airport_owner=True).first()
        if owner is None:
            raise NotFound("Компания-владелец аэропорта не назначена.")
        fleet_by_model = list(
            models.AircraftModel.objects.filter(aircraft__airline=owner)
            .annotate(aircraft_count=Count("aircraft"))
            .order_by("manufacturer", "model_name", "pk")
        )
        return Response({
            "airline_id": owner.pk,
            "airline_name": owner.name,
            "total_aircraft": sum(model.aircraft_count for model in fleet_by_model),
            "models": serializers.FleetModelSerializer(fleet_by_model, many=True).data,
        })
