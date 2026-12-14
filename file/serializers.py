from rest_framework import serializers
from .models import UpdateFile

class UpdateFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UpdateFile
        fields = ["id", "file", "orginal_name", "status", "columns", "rows",
                  "error_messages", "created_at"]
        read_only_fields = ["orginal_name", "status", "columns", "rows", "error_messages"]


    def validate_file(self, value):
        if not value.name.lower().endswith(".pdf"):
            raise serializers.ValidationError({"file": "File must be PDF"})
        return value