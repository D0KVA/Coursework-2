from django import forms
from .models import User
from .password_manager import PasswordManager


class LoginForm(forms.Form):
    email_user = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите ваш email'
        })
    )
    password_user = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите пароль'
        }),
        label="Пароль"
    )


class RegisterForm(forms.ModelForm):
    password_user = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите пароль'
        }),
        label="Пароль"
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Повторите пароль'
        }),
        label="Повторите пароль"
    )

    class Meta:
        model = User
        fields = ("first_name_user", "last_name_user", "middle_name_user",
                  "email_user", "phone_user", "password_user")
        widgets = {
            'first_name_user': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Имя'
            }),
            'last_name_user': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Фамилия'
            }),
            'middle_name_user': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Отчество (необязательно)'
            }),
            'email_user': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Email'
            }),
            'phone_user': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Телефон'
            }),
        }

    def clean_password_user(self):
        password = self.cleaned_data.get('password_user')
        if password:
            is_valid, errors = PasswordManager.validate_password_strength(password)
            if not is_valid:
                raise forms.ValidationError(errors)
        return password

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get("password_user")
        password2 = cleaned.get("password2")

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Пароли не совпадают")

        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data["password_user"]

        # Используем новый менеджер паролей
        user.password_user = PasswordManager.hash_password(password)

        if commit:
            user.save()

        return user
