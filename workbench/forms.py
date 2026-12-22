from django import forms


class UploadForm(forms.Form):
    pdf = forms.FileField()
