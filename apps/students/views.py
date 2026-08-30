from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import UserRole
from apps.accounts.permissions import role_required

from .forms import StudentProfileForm
from .models import StudentProfile
from .services import StudentService


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def student_list(request):
    students = StudentProfile.objects.select_related("user").all()
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "active")
    if query:
        students = students.filter(full_name__icontains=query)
    if status in {"active", "inactive"}:
        students = students.filter(is_active=(status == "active"))
    paginator = Paginator(students, 25)
    page = paginator.get_page(request.GET.get("page"))
    return render(request, "students/list.html", {"page": page, "query": query, "status": status})


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def student_create(request):
    form = StudentProfileForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        StudentService.create(cleaned_data=form.cleaned_data.copy(), actor=request.user)
        messages.success(request, "Student added successfully.")
        return redirect("students:list")
    return render(request, "students/form.html", {"form": form, "title": "Add student"})


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def student_detail(request, pk):
    student = get_object_or_404(StudentProfile.objects.select_related("user"), pk=pk)
    return render(request, "students/detail.html", {"student": student})


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def student_update(request, pk):
    student = get_object_or_404(StudentProfile, pk=pk)
    form = StudentProfileForm(request.POST or None, request.FILES or None, instance=student)
    if request.method == "POST" and form.is_valid():
        StudentService.update(student=student, cleaned_data=form.cleaned_data.copy(), actor=request.user)
        messages.success(request, "Student updated successfully.")
        return redirect("students:detail", pk=student.pk)
    return render(request, "students/form.html", {"form": form, "title": "Edit student", "student": student})


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_POST
def student_deactivate(request, pk):
    student = get_object_or_404(StudentProfile, pk=pk)
    StudentService.deactivate(student=student, actor=request.user)
    messages.success(request, "Student deactivated. Historical attendance was preserved.")
    return redirect("students:list")


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_POST
def student_reactivate(request, pk):
    student = get_object_or_404(StudentProfile, pk=pk)
    StudentService.reactivate(student=student)
    messages.success(request, "Student reactivated.")
    return redirect("students:list")


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_POST
def student_hard_delete(request, pk):
    student = get_object_or_404(StudentProfile, pk=pk)
    try:
        StudentService.hard_delete(student=student, actor=request.user)
    except ValueError:
        messages.error(request, "Only inactive students can be permanently deleted. Deactivate the student first.")
        return redirect("students:list")
    messages.success(request, "Student and all associated history were permanently deleted.")
    return redirect("students:list")
