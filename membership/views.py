from django.shortcuts import render
from django.http import HttpResponse
from rest_framework import viewsets
from .models import Members, Payments, MembershipTypes
from .serializers import MembersSerializer, PaymentsSerializer, MembershipTypesSerializer

def home(request):
    return HttpResponse("<h1>Welcome to the KHS Members API!</h1>")

class MembersViewSet(viewsets.ModelViewSet):
    queryset = Members.objects.all()
    serializer_class = MembersSerializer

class PaymentsViewSet(viewsets.ModelViewSet):
    queryset = Payments.objects.all()
    serializer_class = PaymentsSerializer

class MembershipTypesViewSet(viewsets.ModelViewSet):
    queryset = MembershipTypes.objects.all()
    serializer_class = MembershipTypesSerializer