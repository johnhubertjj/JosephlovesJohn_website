"""Forms used by the shop checkout flow."""

from django import forms


class CheckoutConsentForm(forms.Form):
    """Collect the required acknowledgements before redirecting to Stripe."""

    accept_terms = forms.BooleanField(
        label="I have read the privacy, cookies, terms, and refunds information for this purchase."
    )
    confirm_uk_customer = forms.BooleanField(
        label="I confirm I am a UK-based customer and can provide a UK address in Stripe Checkout."
    )
