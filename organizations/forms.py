from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import Organization, Feedback

class OrganizationForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ['name', 'org_type', 'address']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Tashkilot nomi'}),
            'org_type': forms.Select(attrs={'class': 'form-input'}),
            'address': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'Manzili'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Bo'sh variant o'zbekcha; turlar sohalar bo'yicha guruhlangan
        self.fields['org_type'].choices = [
            ('', "Turini tanlang")
        ] + list(Organization.ORG_TYPES)

class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        # Rasmlar formadan tashqarida, request.FILES.getlist('images')
        # orqali qabul qilinadi — ularning soni o'zgaruvchan.
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-input',
                'rows': 5,
                'placeholder': 'Shu yerga fikr va mulohazalaringizni yozing...'
            }),
        }


# Django'ning o'zbekcha tarjimasi to'liq emas: login va ro'yxatdan o'tish
# formalaridagi ba'zi yozuvlar inglizcha qolib ketadi. Shu yerda aniq
# o'zbekcha matn beramiz.
class UzLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = "Foydalanuvchi nomi"
        self.fields['password'].label = "Parol"
        self.fields['username'].widget.attrs.update({'autocomplete': 'username'})


class UzRegisterForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = "Foydalanuvchi nomi"
        self.fields['username'].help_text = (
            "Lotin harflari, raqamlar va @ . + - _ belgilari, 150 tagacha."
        )
        self.fields['password1'].label = "Parol"
        self.fields['password1'].help_text = (
            "Kamida 8 ta belgi. Faqat raqamdan iborat, juda oddiy yoki "
            "foydalanuvchi nomiga o'xshash bo'lmasin."
        )
        self.fields['password2'].label = "Parolni tasdiqlang"
        self.fields['password2'].help_text = "Tekshirish uchun parolni qayta kiriting."
