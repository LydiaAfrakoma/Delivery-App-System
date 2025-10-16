from django import forms
from .models import Rating


class RatingForm(forms.Form):
    delivery_rating = forms.IntegerField(min_value=1, max_value=5, required=True)
    delivery_person_rating = forms.IntegerField(min_value=1, max_value=5, required=True)
    food_taste_rating = forms.IntegerField(min_value=1, max_value=5, required=True)
    feedback = forms.CharField(widget=forms.Textarea, required=False)
# class RatingForm(forms.ModelForm):
#     class Meta:
#         model = Rating
#         fields = ['delivery_service', 'delivery_person', 'food_taste', 'feedback']