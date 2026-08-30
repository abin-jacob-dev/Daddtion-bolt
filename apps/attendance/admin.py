from django.contrib import admin

from .models import AttendanceRecord, AttendanceSession


class AttendanceRecordInline(admin.TabularInline):
    model = AttendanceRecord
    extra = 0
    readonly_fields = ("created_at", "updated_at")


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ("date", "status", "submission_time", "created_by", "updated_by")
    list_filter = ("status", "date")
    search_fields = ("leave_reason", "created_by__email")
    readonly_fields = ("created_at", "updated_at", "submission_time")
    inlines = (AttendanceRecordInline,)


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("student", "attendance_session", "status", "updated_by")
    list_filter = ("status", "attendance_session__date")
    search_fields = ("student__full_name", "note")
    readonly_fields = ("created_at", "updated_at")
