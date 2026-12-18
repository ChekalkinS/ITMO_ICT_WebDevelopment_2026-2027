from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("airlines", views.AirlineViewSet)
router.register("aircraft-models", views.AircraftModelViewSet)
router.register("aircraft", views.AircraftViewSet)
router.register("airports", views.AirportViewSet)
router.register("routes", views.RouteViewSet)
router.register("employees", views.EmployeeViewSet)
router.register("employments", views.EmploymentViewSet)
router.register("crews", views.CrewViewSet)
router.register("crew-memberships", views.CrewMembershipViewSet)
router.register("flights", views.FlightViewSet)
router.register("transit-stops", views.TransitStopViewSet)
router.register("flight-crew-assignments", views.FlightCrewAssignmentViewSet)

urlpatterns = [
    path("reports/owner-fleet/", views.OwnerFleetReportView.as_view(), name="owner-fleet-report"),
] + router.urls
