from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.decorators import api_view
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .export import FORMATS
from .models import UpdateFile
from .serializers import UpdateFileSerializer
from .tasks import process_file


from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        return token


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class PublicView(APIView):
    permission_classes = [AllowAny]


class FileListCreateView(generics.ListCreateAPIView):
    serializer_class = UpdateFileSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return UpdateFile.objects.filter(owner=self.request.user).order_by(
            "-created_at"
        )

    def perform_create(self, serializer):
        obj = serializer.save(owner=self.request.user)
        process_file.delay(obj.id)


@api_view(["GET"])
def export_file(request, pk):
    if not request.user or not request.user.is_authenticated:
        return Response(
            {"detail": "Authentication credentials were not provided."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    obj = get_object_or_404(UpdateFile, pk=pk, owner=request.user)

    fmt = request.query_params.get("format", "xlsx").lower()
    if fmt not in FORMATS:
        return HttpResponseBadRequest("Format not supported")

    if obj.status != UpdateFile.Status.Done:
        return Response(
            {"detail": "File is not processed yet."},
            status=status.HTTP_409_CONFLICT,
        )

    build, content_type = FORMATS[fmt]
    content = build(obj.columns, obj.rows)

    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="natija_{obj.pk}.{fmt}"'
    return response