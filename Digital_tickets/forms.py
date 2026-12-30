from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import CustomUser, Service, ServiceCentre, ProviderAssignment


class CustomerSignUpForm(UserCreationForm):
    full_name = forms.CharField(max_length=150, label="Full name")
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=20, label="Phone number")

    class Meta:
        model = CustomUser
        fields = ("full_name", "username", "email", "phone_number")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if CustomUser.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("An account already uses this username.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account already uses this email address.")
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data["phone_number"].strip()
        if CustomUser.objects.filter(phone_number=phone).exists():
            raise forms.ValidationError("An account already uses this phone number.")
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        parts = self.cleaned_data["full_name"].strip().split(maxsplit=1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.email = self.cleaned_data["email"]
        user.phone_number = self.cleaned_data["phone_number"].strip()
        user.role = CustomUser.CUSTOMER
        if commit:
            user.save()
        return user


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ("username", "email", "phone_number", "first_name", "last_name", "role")


class CustomUserChangeForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = "__all__"


class CustomerProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ("first_name", "last_name", "email", "phone_number")
        labels = {
            "first_name": "First name",
            "last_name": "Last name",
            "phone_number": "Phone number",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Another account already uses this email address.")
        return email


class ServiceAdminForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = "__all__"




class ServiceProviderCreationForm(UserCreationForm):
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=20)

    class Meta:
        model = CustomUser
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "phone_number",
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email address is already registered.")

        return email

    def clean_phone_number(self):
        phone = self.cleaned_data["phone_number"].strip()

        if CustomUser.objects.filter(phone_number=phone).exists():
            raise forms.ValidationError("This phone number is already registered.")

        return phone

    def save(self, commit=True):
        provider = super().save(commit=False)
        provider.email = self.cleaned_data["email"]
        provider.phone_number = self.cleaned_data["phone_number"]
        provider.role = CustomUser.SERVICE_PROVIDER

        if commit:
            provider.save()

        return provider


class ProviderAssignmentForm(forms.ModelForm):
    class Meta:
        model = ProviderAssignment
        fields = ("provider", "service_centre", "services", "is_active")
        widgets = {
            "services": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["provider"].queryset = CustomUser.objects.filter(
            role=CustomUser.SERVICE_PROVIDER,
            is_active=True,
            is_staff=False,
        )

        self.fields["service_centre"].queryset = ServiceCentre.objects.filter(
            is_active=True
        )

        self.fields["services"].queryset = Service.objects.filter(
            is_active=True
        )

    def clean(self):
        cleaned_data = super().clean()
        provider = cleaned_data.get("provider")
        centre = cleaned_data.get("service_centre")

        if provider and centre:
            existing = ProviderAssignment.objects.filter(
                provider=provider,
                service_centre=centre,
            )

            if self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)

            if existing.exists():
                raise forms.ValidationError(
                    "This provider is already assigned to this service centre."
                )

        return cleaned_data
