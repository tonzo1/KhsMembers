# members/serializers.py

from rest_framework import serializers
from .models import Members, Payments, MembershipTypes

class MembersSerializer(serializers.ModelSerializer):
    class Meta:
        model = Members
        fields = '__all__'  # This includes all fields from the model

class PaymentsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payments
        fields = '__all__'

class MembershipTypesSerializer(serializers.ModelSerializer):
    class Meta:
        model = MembershipTypes
        fields = '__all__'