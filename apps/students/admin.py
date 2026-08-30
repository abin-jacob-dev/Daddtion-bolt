from django.contrib import admin

from .models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "contact_email", "is_active", "date_of_joining")
    list_filter = ("is_active", "date_of_joining")
    search_fields = ("full_name", "contact_email", "phone_number")
    readonly_fields = ("created_at", "updated_at", "deactivated_at", "deactivated_by")
