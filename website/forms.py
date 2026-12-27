import re

from django import forms

from crm.models import ContactSubmission, Member


class JoinForm(forms.Form):
    """The single registration form. Limits mirror ContactSubmission, so a long
    value is an inline error rather than a database error on PostgreSQL."""

    ROUTE_CHOICES = [
        ('one_to_one', 'One-to-one mentorship'),
        ('iron_circle', 'An Iron Circle'),
        ('not_sure', "I'm not sure yet"),
    ]

    name = forms.CharField(
        label='Full name', max_length=200,
        error_messages={'required': 'Please tell us your name.'},
        widget=forms.TextInput(attrs={'autocomplete': 'name'}))
    email = forms.EmailField(
        label='Email', max_length=254,
        error_messages={
            'required': 'Please add your email so a leader can reach you.',
            'invalid': 'That email does not look right. Please check it, for example name@example.com.',
        },
        widget=forms.EmailInput(attrs={'autocomplete': 'email'}))
    phone = forms.CharField(
        label='Phone', max_length=20, required=False,
        widget=forms.TextInput(attrs={'type': 'tel', 'autocomplete': 'tel'}))
    city = forms.CharField(
        label='Town or city', max_length=100, required=False,
        widget=forms.TextInput(attrs={'autocomplete': 'address-level2'}))
    route = forms.ChoiceField(
        label='What are you looking for?', choices=ROUTE_CHOICES, required=False,
        widget=forms.RadioSelect)
    how_heard = forms.ChoiceField(
        label='How did you hear about us?', required=False,
        choices=[('', 'Choose one')] + Member.HOW_HEARD_CHOICES)
    message = forms.CharField(
        label='Anything you want us to know?', max_length=2000, required=False,
        widget=forms.Textarea(attrs={'rows': 4}))
    consent = forms.BooleanField(
        label='I agree to be contacted by Chambers of Men.',
        error_messages={'required': 'Please tick the box so we have your permission to contact you.'})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _describe_errors(self)

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        if phone and not re.fullmatch(r'\+?[\d\s()\-.]{7,20}', phone):
            raise forms.ValidationError('Please check the phone number, or leave it blank.')
        return phone

    def save(self):
        data = self.cleaned_data
        message = data['message'].strip()
        # There is no column for the route yet, so it travels at the top of the
        # message, where leaders already read it in the CRM.
        if data['route']:
            route = dict(self.ROUTE_CHOICES)[data['route']]
            message = f'Looking for: {route}\n\n{message}'.strip()
        return ContactSubmission.objects.create(
            name=data['name'], email=data['email'], phone=data['phone'],
            city=data['city'], how_heard=data['how_heard'], message=message)


class ContactForm(forms.Form):
    name = forms.CharField(
        label='Your name', max_length=200,
        error_messages={'required': 'Please tell us your name.'},
        widget=forms.TextInput(attrs={'autocomplete': 'name'}))
    email = forms.EmailField(
        label='Email', max_length=254,
        error_messages={
            'required': 'Please add your email so we can reply.',
            'invalid': 'That email does not look right. Please check it, for example name@example.com.',
        },
        widget=forms.EmailInput(attrs={'autocomplete': 'email'}))
    message = forms.CharField(
        label='Your message', max_length=2000,
        error_messages={'required': 'Please write a short message.'},
        widget=forms.Textarea(attrs={'rows': 6}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _describe_errors(self)

    def save(self):
        data = self.cleaned_data
        # bulk_create skips post_save on purpose. The signal on this model
        # enrols the sender as a prospect and starts the welcome email
        # sequence, which is wrong for a man who only asked a question.
        return ContactSubmission.objects.bulk_create([ContactSubmission(
            name=data['name'], email=data['email'], message=data['message'],
            how_heard='Contact page')])[0]


def _describe_errors(form):
    """Tie each inline error to its field for screen readers."""
    if form.is_bound:
        for name in form.errors:
            if name in form.fields:
                form.fields[name].widget.attrs.update({
                    'aria-invalid': 'true', 'aria-describedby': f'{form[name].id_for_label}-error'})
