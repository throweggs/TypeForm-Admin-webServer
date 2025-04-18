from django import forms
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class CapitanLoginUpdateForm(forms.Form):
    """
    Form for updating Capitan login credentials.
    """

    capitan_username = forms.CharField(
        label="New Capitan Username",
        max_length=100,
        required=True,
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    capitan_password = forms.CharField(
        label="New Capitan Password",
        max_length=100,
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=True,
    )

    def clean_renewal_date(self):
        """
        Check that the data is not empty.
        """
        capitan_username = self.cleaned_data["capitan_username"]
        capitan_password = self.cleaned_data["capitan_password"]

        # Check if a date is not in the past.
        if capitan_username == "":
            raise ValidationError(_("Empty Field - Please enter a username"))

        if capitan_password == "":
            raise ValidationError(_("Empty Field - Please enter a password"))

        # Remember to always return the cleaned data.
        return self.cleaned_data


class TypeformKeyUpdateForm(forms.Form):
    """
    Form for updating TypeForm key.
    """

    webhook_address = forms.CharField(
        label="Webhook Address",
        max_length=200,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "name": "webhook_address",
                "id": "webhook_address",
                "disabled": "true",
            }
        ),
        required=True,
        initial="https://webhook_URL/hook",
    )

    typeform_key = forms.CharField(
        label="New Secret",
        max_length=20,
        widget=forms.TextInput(
            attrs={"class": "form-control bi bi-copy", "disabled": "true"}
        ),
        required=True,
        initial=hex(20),
    )
