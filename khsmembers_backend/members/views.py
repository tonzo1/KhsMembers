# khsmembers_backend/members/views.py

import csv
import io
import json
import openpyxl
from datetime import datetime # Added for filename timestamps

from rest_framework import viewsets, status, permissions
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.http import HttpResponse # Added for file downloads

from .models import MemberProfile, MembershipType
from .serializers import (
    UserRegistrationSerializer, UserSerializer, UserProfileSerializer,
    MembershipTypeSerializer, MemberProfileSerializer, MemberUploadSerializer,
    MemberUpdateSerializer
)

User = get_user_model()

# --- Custom Auth Views ---
class UserRegistrationView(APIView):
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserLoginView(APIView):
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)
        if user:
            token, _ = Token.objects.get_or_create(user=user)
            return Response({'token': token.key, 'user_id': user.pk, 'username': user.username, 'is_staff': user.is_staff})
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_400_BAD_REQUEST)

class UserLogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()
        return Response({'message': 'Logged out successfully'}, status=status.HTTP_200_OK)

class UserProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        serializer = UserSerializer(user)
        return Response(serializer.data)

# --- ViewSets for CRUD Operations ---
class MembershipTypeViewSet(viewsets.ModelViewSet):
    queryset = MembershipType.objects.all()
    serializer_class = MembershipTypeSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

class MemberProfileViewSet(viewsets.ModelViewSet):
    serializer_class = MemberProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self, *args, **kwargs):
        user = self.request.user
        # If the user is staff (admin), return all member profiles
        if user.is_staff:
            return MemberProfile.objects.all().select_related('user', 'membership_type')
        # Otherwise, return only the current user's profile
        return MemberProfile.objects.filter(user=user).select_related('user', 'membership_type')

# --- Bulk Import View ---
class BulkMemberUploadView(APIView):
    permission_classes = [permissions.IsAdminUser]
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, *args, **kwargs):
        if 'file' not in request.data:
            return Response({'error': 'No file was provided.'}, status=status.HTTP_400_BAD_REQUEST)
        uploaded_file = request.data['file']
        file_name = uploaded_file.name
        if file_name.endswith('.csv'):
            reader_data = self._read_csv(uploaded_file)
        elif file_name.endswith('.tsv'):
            reader_data = self._read_tsv(uploaded_file)
        elif file_name.endswith('.json'):
            reader_data = self._read_json(uploaded_file)
        elif file_name.endswith('.xlsx'):
            reader_data = self._read_xlsx(uploaded_file)
        else:
            return Response({'error': 'Unsupported file format. Please use CSV, TSV, JSON, or XLSX.'}, status=status.HTTP_400_BAD_REQUEST)
        if reader_data is None:
            return Response({'error': 'Failed to process file data.'}, status=status.HTTP_400_BAD_REQUEST)
        successful_uploads = []
        errors = []
        for i, row_data in enumerate(reader_data):
            serializer = MemberUploadSerializer(data=row_data)
            if serializer.is_valid():
                try:
                    user = serializer.save()
                    successful_uploads.append(user.username)
                except Exception as e:
                    errors.append(f"Row {i+1} ({row_data.get('username', 'N/A')}): {str(e)}")
            else:
                errors.append(f"Row {i+1} ({row_data.get('username', 'N/A')}): {serializer.errors}")
        if errors:
            return Response({
                'message': f'Successfully uploaded {len(successful_uploads)} members with errors on {len(errors)} rows.',
                'errors': errors
            }, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            'message': f'Successfully uploaded {len(successful_uploads)} members.',
            'count': len(successful_uploads)
        }, status=status.HTTP_201_CREATED)

    def _read_csv(self, file):
        file_data = file.read().decode("utf-8")
        io_string = io.StringIO(file_data)
        return list(csv.DictReader(io_string))
    def _read_tsv(self, file):
        file_data = file.read().decode("utf-8")
        io_string = io.StringIO(file_data)
        return list(csv.DictReader(io_string, delimiter='\t'))
    def _read_json(self, file):
        try:
            file_data = file.read().decode("utf-8")
            return json.loads(file_data)
        except json.JSONDecodeError:
            return None
    def _read_xlsx(self, file):
        try:
            workbook = openpyxl.load_workbook(file)
            sheet = workbook.active
            rows = []
            headers = [cell.value for cell in sheet[1]]
            for row in sheet.iter_rows(min_row=2, values_only=True):
                rows.append(dict(zip(headers, row)))
            return rows
        except Exception:
            return None


# --- Bulk Update View ---
class BulkMemberUpdateView(APIView):
    permission_classes = [permissions.IsAdminUser]
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, *args, **kwargs):
        if 'file' not in request.data:
            return Response({'error': 'No file was provided.'}, status=status.HTTP_400_BAD_REQUEST)
        
        uploaded_file = request.data['file']
        file_name = uploaded_file.name

        if file_name.endswith('.csv'):
            reader_data = self._read_csv(uploaded_file)
        elif file_name.endswith('.tsv'):
            reader_data = self._read_tsv(uploaded_file)
        elif file_name.endswith('.json'):
            reader_data = self._read_json(uploaded_file)
        elif file_name.endswith('.xlsx'):
            reader_data = self._read_xlsx(uploaded_file)
        else:
            return Response({'error': 'Unsupported file format. Please use CSV, TSV, JSON, or XLSX.'}, status=status.HTTP_400_BAD_REQUEST)

        if reader_data is None:
            return Response({'error': 'Failed to process file data.'}, status=status.HTTP_400_BAD_REQUEST)

        updated_members = []
        errors = []

        with transaction.atomic():
            for i, row_data in enumerate(reader_data):
                username = row_data.get('username')
                email = row_data.get('email')

                try:
                    user_to_update = None
                    if username:
                        user_to_update = User.objects.get(username=username)
                    elif email:
                        user_to_update = User.objects.get(email=email)
                    else:
                        errors.append(f"Row {i+1}: Missing identifier (username or email).")
                        continue

                    serializer = MemberUpdateSerializer(instance=user_to_update, data=row_data, partial=True)
                    if serializer.is_valid():
                        serializer.save()
                        updated_members.append(user_to_update.username)
                    else:
                        errors.append(f"Row {i+1} ({username or email}): {serializer.errors}")

                except User.DoesNotExist:
                    errors.append(f"Row {i+1} ({username or email}): User does not exist.")
                except Exception as e:
                    errors.append(f"Row {i+1} ({username or email}): An unexpected error occurred: {str(e)}")

        if errors:
            return Response({
                'message': f'Successfully updated {len(updated_members)} members with errors on {len(errors)} rows.',
                'errors': errors
            }, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'message': f'Successfully updated {len(updated_members)} members.',
            'count': len(updated_members)
        }, status=status.HTTP_200_OK)

    def _read_csv(self, file):
        file_data = file.read().decode("utf-8")
        io_string = io.StringIO(file_data)
        return list(csv.DictReader(io_string))
    def _read_tsv(self, file):
        file_data = file.read().decode("utf-8")
        io_string = io.StringIO(file_data)
        return list(csv.DictReader(io_string, delimiter='\t'))
    def _read_json(self, file):
        try:
            file_data = file.read().decode("utf-8")
            return json.loads(file_data)
        except json.JSONDecodeError:
            return None
    def _read_xlsx(self, file):
        try:
            workbook = openpyxl.load_workbook(file)
            sheet = workbook.active
            rows = []
            headers = [cell.value for cell in sheet[1]]
            for row in sheet.iter_rows(min_row=2, values_only=True):
                rows.append(dict(zip(headers, row)))
            return rows
        except Exception:
            return None


# NEW: Bulk Member Export View
class BulkMemberExportView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request, *args, **kwargs):
        file_format = request.query_params.get('format', 'csv').lower() # Default to CSV
        
        # Fetch all member profiles
        queryset = MemberProfile.objects.all().select_related('user', 'membership_type')
        serializer = MemberProfileSerializer(queryset, many=True)
        data = serializer.data

        # Prepare response based on format
        response = HttpResponse(content_type='text/csv') # Default content type
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        filename = f"members_export_{timestamp}"

        if file_format == 'csv':
            response['Content-Disposition'] = f'attachment; filename="{filename}.csv"'
            writer = csv.writer(response)

            # Write headers dynamically from serializer fields
            # Flatten user and membership_type fields for CSV header
            headers = [
                'id', 'username', 'email', 'first_name', 'last_name', 'phone_number',
                'membership_type_name', 'membership_type_price', 'date_of_birth',
                'address', 'city', 'country', 'zip_code', 'membership_start_date',
                'membership_end_date', 'status', 'is_active', 'is_subscribed'
            ]
            writer.writerow(headers)

            # Write data rows
            for profile_data in data:
                user_data = profile_data.get('user', {})
                membership_type_data = profile_data.get('membership_type', {})

                row = [
                    profile_data.get('id'),
                    user_data.get('username'),
                    user_data.get('email'),
                    user_data.get('first_name'),
                    user_data.get('last_name'),
                    user_data.get('phone_number'),
                    membership_type_data.get('name'),
                    membership_type_data.get('price'),
                    profile_data.get('date_of_birth'),
                    profile_data.get('address'),
                    profile_data.get('city'),
                    profile_data.get('country'),
                    profile_data.get('zip_code'),
                    profile_data.get('membership_start_date'),
                    profile_data.get('membership_end_date'),
                    profile_data.get('status'),
                    profile_data.get('is_active'),
                    profile_data.get('is_subscribed'),
                ]
                writer.writerow(row)
            return response

        elif file_format == 'json':
            response['Content-Type'] = 'application/json'
            response['Content-Disposition'] = f'attachment; filename="{filename}.json"'
            return HttpResponse(json.dumps(data, indent=4), content_type='application/json')

        elif file_format == 'xlsx':
            response['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            response['Content-Disposition'] = f'attachment; filename="{filename}.xlsx"'
            
            # Create a new workbook and select the active sheet
            workbook = openpyxl.Workbook()
            sheet = workbook.active
            sheet.title = "Members"

            # Define headers for XLSX
            headers = [
                'ID', 'Username', 'Email', 'First Name', 'Last Name', 'Phone Number',
                'Membership Type', 'Membership Price', 'Date of Birth',
                'Address', 'City', 'Country', 'Zip Code', 'Membership Start Date',
                'Membership End Date', 'Status', 'Is Active', 'Is Subscribed'
            ]
            sheet.append(headers) # Write headers to the first row

            # Write data rows
            for profile_data in data:
                user_data = profile_data.get('user', {})
                membership_type_data = profile_data.get('membership_type', {})

                row = [
                    profile_data.get('id'),
                    user_data.get('username'),
                    user_data.get('email'),
                    user_data.get('first_name'),
                    user_data.get('last_name'),
                    user_data.get('phone_number'),
                    membership_type_data.get('name'),
                    membership_type_data.get('price'),
                    profile_data.get('date_of_birth'),
                    profile_data.get('address'),
                    profile_data.get('city'),
                    profile_data.get('country'),
                    profile_data.get('zip_code'),
                    profile_data.get('membership_start_date'),
                    profile_data.get('membership_end_date'),
                    profile_data.get('status'),
                    profile_data.get('is_active'),
                    profile_data.get('is_subscribed'),
                ]
                sheet.append(row)

            # Save workbook to an in-memory file
            buffer = io.BytesIO()
            workbook.save(buffer)
            buffer.seek(0)
            response.write(buffer.getvalue())
            return response

        else:
            return Response({'error': 'Invalid format requested. Supported formats: csv, json, xlsx.'}, status=status.HTTP_400_BAD_REQUEST)