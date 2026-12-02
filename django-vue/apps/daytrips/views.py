from django.shortcuts import render
from rest_framework import viewsets, status
from .models import Daytrip, Activity, Attendee
from .serializers import DaytripSerializer, ActivitySerializer, AttendeeSerializer, PlanRequestSerializer
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from .planner import plan_day, straight_line_matrix, time_to_minutes, minutes_to_time

class DaytripViewSet(viewsets.ModelViewSet):
    queryset = Daytrip.objects.all()
    serializer_class = DaytripSerializer
    #permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'code'

    @action(detail=True, methods=["post"], url_path="plan")
    def plan(self, request, code=None):
        daytrip = self.get_object()

        serializer = PlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if "start_activity_id" in serializer.validated_data and serializer.validated_data["start_activity_id"] is not None:
            return Response(
                {
                    "detail": "start_activity_id is currently ignored",
                }, 
                status=status.HTTP_400_BAD_REQUEST
            )

        activities = list(daytrip.activities.order_by("id"))

        placeable = [x for x in activities if x.lat is not None and x.lng is not None]
        skipped = [
            {"id": x.id, "name": x.name} for x in activities if x.lat is None or x.lng is None
        ]

        if len(placeable) > 50:
            return Response(
                {
                    "detail": "too many activities 50+",
                }, 
                status=status.HTTP_400_BAD_REQUEST
            )

        stops = []
        for activity in placeable:
            stops.append({
                "id": activity.id,
                "name": activity.name,
                "lat": activity.lat,
                "lng": activity.lng,
                "duration_min": max(activity.duration_min, 1),
                "opens_min": time_to_minutes(activity.opens_at),
                "closes_min": time_to_minutes(activity.closes_at),
                "priority": activity.priority
            })

        options = serializer.validated_data
        matrix = straight_line_matrix(stops, options["speed_kmh"])

        result = plan_day(stops, matrix, options["day_start_min"], options["day_end_min"])

        if options["apply"]:
            activities_by_id = {activity.id: activity for activity in activities}
            with transaction.atomic():
                for item in result["plan"]:
                    activity = activities_by_id.get(item["id"])
                    activity.start_time = minutes_to_time(item["start_time"])
                    activity.save(update_fields=["start_time"])

        return Response({
                **result,
                "skipped": skipped,
                "applied": options["apply"],
            }, 
            status=status.HTTP_200_OK
        )
        
class ActivityViewSet(viewsets.ModelViewSet):
    queryset = Activity.objects.all()
    serializer_class = ActivitySerializer
    #permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'id'

class AttendeeViewSet(viewsets.ModelViewSet):
    queryset = Attendee.objects.all()
    serializer_class = AttendeeSerializer
