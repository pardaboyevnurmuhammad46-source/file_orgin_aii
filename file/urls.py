from django.urls import path

from .views import FileListCreateView, export_file

urlpatterns = [
    path("files/", FileListCreateView.as_view()),
    path("files/<int:pk>/export/", export_file),

]