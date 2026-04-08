from django import forms
from django.forms import ValidationError
from django.contrib.auth.models import User
from .models import *
from django.contrib.auth.forms import UserCreationForm

# class RegistrationForm(forms.ModelForm):
#     password = forms.CharField(widget=forms.PasswordInput)
#     confirm_password = forms.CharField(widget=forms.PasswordInput)
#     phone = forms.CharField(max_length=15)
#     address = forms.CharField(widget=forms.Textarea)
#     city = forms.ModelChoiceField(queryset=City.objects.all())
#     state = forms.ModelChoiceField(queryset=State.objects.all())
#     pincode = forms.CharField(max_length=10)
#     profile_pic = forms.ImageField(required=False)
#     skill = forms.ModelMultipleChoiceField(queryset=Skill.objects.all(),widget=forms.CheckboxSelectMultiple)
#     experience_years = forms.IntegerField(required=True)
#     about_worker = forms.CharField(widget=forms.Textarea,required=False)
#     id_proof = forms.ImageField(required=True)
#     licence = forms.FileField(required=True)

#     class Meta:
#         model = User
#         fields = ['username','first_name','last_name','email','password','role']


#     def clean(self):
#         cleaned_data = super.clean()
#         password = cleaned_data.get("password")
#         confirm_password = cleaned_data.get("confirm_password")

#         if(password != confirm_password):
#             raise
#         forms.ValidationError("Passwords do not match!!!")

#         return cleaned_data

from django import forms
from .models import WorkerAvailability


class AvailabilityForm(forms.ModelForm):

    class Meta:
        model = WorkerAvailability
        fields = ['start_time', 'end_time', 'is_available']