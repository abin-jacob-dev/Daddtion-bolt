from django import forms


class AttendanceDateForm(forms.Form):
    attendance_date = forms.DateField(
        label="Attendance date",
        widget=forms.DateInput(attrs={"type": "date"}),
    )


class ClubLeaveForm(forms.Form):
    leave_date = forms.DateField(
        label="Leave date",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    reason = forms.CharField(label="Reason", required=False, max_length=255)
