from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    phone = forms.CharField(max_length=15, required=False, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Phone number (required)'
    }))

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            # Save phone to profile
            phone = self.cleaned_data.get('phone')
            if phone:
                user.profile.phone = phone
                user.profile.save()
        return user


class CheckoutForm(forms.Form):
    phone = forms.CharField(
        max_length=15, 
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your phone number',
            'id': 'phone'
        })
    )
    delivery_address = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Enter delivery address',
            'rows': 3,
            'id': 'delivery_address'
        })
    )
    latitude = forms.DecimalField(required=False, widget=forms.HiddenInput(attrs={'id': 'latitude'}))
    longitude = forms.DecimalField(required=False, widget=forms.HiddenInput(attrs={'id': 'longitude'}))
    full_address = forms.CharField(required=False, widget=forms.HiddenInput(attrs={'id': 'full_address'}))
    address_type = forms.CharField(
        required=False, 
        initial='manual',
        widget=forms.HiddenInput(attrs={'id': 'address_type'})
    )
    landmark = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Landmark (optional)',
            'id': 'landmark'
        })
    )
    
    payment_method = forms.ChoiceField(
        required=True,
        choices=[('cod', 'Cash on Delivery'), ('esewa', 'eSewa')],
        widget=forms.RadioSelect(attrs={'class': 'payment-radio'})
    )
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Pre-fill phone and address if user has them saved in profile
        if user and hasattr(user, 'profile'):
            if user.profile.phone:
                self.fields['phone'].initial = user.profile.phone
            if user.profile.address:
                self.fields['delivery_address'].initial = user.profile.address
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Automatically set address_type based on GPS coordinates
        latitude = cleaned_data.get('latitude')
        longitude = cleaned_data.get('longitude')
        
        if latitude and longitude:
            cleaned_data['address_type'] = 'gps'
        else:
            cleaned_data['address_type'] = 'manual'
        
        return cleaned_data