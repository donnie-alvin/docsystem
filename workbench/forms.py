from django import forms
from django.core.validators import MinValueValidator


class UploadForm(forms.Form):
    pdf = forms.FileField()


class ReviewForm(forms.Form):
    revision = forms.IntegerField(validators=[MinValueValidator(0)], required=True)
    supplier_name = forms.CharField(max_length=200, required=False)
    invoice_number = forms.CharField(max_length=200, required=False)
    invoice_date = forms.CharField(required=False)
    due_date = forms.CharField(required=False)
    currency = forms.CharField(required=False)
    subtotal = forms.CharField(required=False)
    tax = forms.CharField(required=False)
    total = forms.CharField(required=False)
    supplier_name_reason = forms.ChoiceField(choices=[("", "None"), ("missing_extraction", "Missing extraction"), ("ambiguous_source", "Ambiguous source"), ("wrong_value", "Wrong value"), ("normalization", "Normalization"), ("manual_no_text", "Manual no text"), ("manual_extraction_failed", "Manual extraction failed"), ("other", "Other")], required=False)
    invoice_number_reason = forms.ChoiceField(choices=[("", "None"), ("missing_extraction", "Missing extraction"), ("ambiguous_source", "Ambiguous source"), ("wrong_value", "Wrong value"), ("normalization", "Normalization"), ("manual_no_text", "Manual no text"), ("manual_extraction_failed", "Manual extraction failed"), ("other", "Other")], required=False)
    invoice_date_reason = forms.ChoiceField(choices=[("", "None"), ("missing_extraction", "Missing extraction"), ("ambiguous_source", "Ambiguous source"), ("wrong_value", "Wrong value"), ("normalization", "Normalization"), ("manual_no_text", "Manual no text"), ("manual_extraction_failed", "Manual extraction failed"), ("other", "Other")], required=False)
    due_date_reason = forms.ChoiceField(choices=[("", "None"), ("missing_extraction", "Missing extraction"), ("ambiguous_source", "Ambiguous source"), ("wrong_value", "Wrong value"), ("normalization", "Normalization"), ("manual_no_text", "Manual no text"), ("manual_extraction_failed", "Manual extraction failed"), ("other", "Other")], required=False)
    currency_reason = forms.ChoiceField(choices=[("", "None"), ("missing_extraction", "Missing extraction"), ("ambiguous_source", "Ambiguous source"), ("wrong_value", "Wrong value"), ("normalization", "Normalization"), ("manual_no_text", "Manual no text"), ("manual_extraction_failed", "Manual extraction failed"), ("other", "Other")], required=False)
    subtotal_reason = forms.ChoiceField(choices=[("", "None"), ("missing_extraction", "Missing extraction"), ("ambiguous_source", "Ambiguous source"), ("wrong_value", "Wrong value"), ("normalization", "Normalization"), ("manual_no_text", "Manual no text"), ("manual_extraction_failed", "Manual extraction failed"), ("other", "Other")], required=False)
    tax_reason = forms.ChoiceField(choices=[("", "None"), ("missing_extraction", "Missing extraction"), ("ambiguous_source", "Ambiguous source"), ("wrong_value", "Wrong value"), ("normalization", "Normalization"), ("manual_no_text", "Manual no text"), ("manual_extraction_failed", "Manual extraction failed"), ("other", "Other")], required=False)
    total_reason = forms.ChoiceField(choices=[("", "None"), ("missing_extraction", "Missing extraction"), ("ambiguous_source", "Ambiguous source"), ("wrong_value", "Wrong value"), ("normalization", "Normalization"), ("manual_no_text", "Manual no text"), ("manual_extraction_failed", "Manual extraction failed"), ("other", "Other")], required=False)
    other_note = forms.CharField(max_length=500, required=False)


class RejectForm(forms.Form):
    revision = forms.IntegerField(validators=[MinValueValidator(0)], required=True)
    reason = forms.CharField(max_length=500, required=True)
