from celery import shared_task

from .models import UpdateFile


@shared_task
def process_file(file_id):
    from .model import extract_file

    try:
        obj = UpdateFile.objects.get(id=file_id)
    except UpdateFile.DoesNotExist:
        return

    obj.mark_processed()
    try:
        columns, rows = extract_file(obj.file.path)
        if not rows:
            raise ValueError("Fayldan ma'lumot topilmadi")
        obj.mark_done(columns, rows)
    except Exception as e:
        obj.mark_error(str(e))