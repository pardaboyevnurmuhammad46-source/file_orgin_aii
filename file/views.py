from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, BasePermission, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from allauth.account.models import EmailAddress

from .export import FORMATS
from .models import UpdateFile
from .serializers import UpdateFileSerializer
from .tasks import process_file


class IsEmailVerified(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser or request.user.is_staff:
            return True
        return EmailAddress.objects.filter(user=request.user, verified=True).exists()


def email_verified_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("account_login")
        if not request.user.is_superuser and not request.user.is_staff:
            if not EmailAddress.objects.filter(user=request.user, verified=True).exists():
                return render(request, "account/verification_sent.html", status=403)
        return view_func(request, *args, **kwargs)
    return wrapper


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
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def get_queryset(self):
        return UpdateFile.objects.filter(owner=self.request.user).order_by(
            "-created_at"
        )

    def perform_create(self, serializer):
        obj = serializer.save(owner=self.request.user)
        process_file.delay(obj.id)


@api_view(["GET"])
@permission_classes([IsAuthenticated, IsEmailVerified])
def export_file(request, pk):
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


@login_required
@email_verified_required
@ensure_csrf_cookie
def file_list_view(request):
    if request.method == "POST":
        file_obj = request.FILES.get("file")
        if file_obj:
            if not file_obj.name.lower().endswith(".pdf"):
                return render(request, "files.html", {
                    "files": UpdateFile.objects.filter(owner=request.user).order_by("-created_at"),
                    "error": "Fayl PDF formatida bo'lishi kerak"
                })
            obj = UpdateFile.objects.create(
                file=file_obj,
                owner=request.user
            )
            process_file.delay(obj.id)
            return redirect("file_list")
    
    files = UpdateFile.objects.filter(owner=request.user).order_by("-created_at")
    return render(request, "files.html", {"files": files})