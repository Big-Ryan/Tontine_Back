from django.db import transaction
from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

from .serializers import (
    UserSerializer,
    UserRegistrationSerializer,
    CustomTokenObtainPairSerializer,
    ChangePasswordSerializer,
    UserUpdateSerializer,
    AdminUserCreateSerializer,
    UserListSerializer,
)
from .permissions import (
    IsAdmin,
    IsSuperAdmin,
    IsOwnerOrSuperAdmin,
    CanCreateAdmin,
    CanViewAllUsers
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):

    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = UserRegistrationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)

        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            },
            'message': 'Inscription réussie !'
        }, status=status.HTTP_201_CREATED)


class CustomTokenObtainPairView(TokenObtainPairView):

    serializer_class = CustomTokenObtainPairSerializer


class LogoutView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if not refresh_token:
                return Response(
                    {"error": "Le refresh token est requis."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            token = RefreshToken(refresh_token)
            token.blacklist()

            return Response(
                {"message": "Déconnexion réussie."},
                status=status.HTTP_205_RESET_CONTENT
            )
        except Exception as e:
            return Response(
                {"error": "Token invalide ou déjà blacklisté."},
                status=status.HTTP_400_BAD_REQUEST
            )


class UserProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = UserUpdateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def retrieve(self, request, *args, **kwargs):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class ChangePasswordView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            request.user.set_password(serializer.validated_data['new_password'])
            request.user.save()

            return Response(
                {"message": "Mot de passe changé avec succès."},
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminUserListView(generics.ListAPIView):

    serializer_class = UserListSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:
            queryset = User.objects.all()

            role = self.request.query_params.get('role', None)
            is_active = self.request.query_params.get('is_active', None)

            if role:
                queryset = queryset.filter(role=role)
            if is_active is not None:
                queryset = queryset.filter(is_active=is_active.lower() == 'true')

            return queryset

        return User.objects.filter(id=user.id)


class AdminUserCreateView(generics.CreateAPIView):

    queryset = User.objects.all()
    serializer_class = AdminUserCreateSerializer
    permission_classes = [CanCreateAdmin]

    def get_serializer_context(self):

        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):

        user = serializer.save()

class AdminUserDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdmin, IsOwnerOrSuperAdmin]

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:
            return User.objects.all()

        return User.objects.filter(id=user.id)

    def perform_destroy(self, instance):

        if instance.id == self.request.user.id:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Vous ne pouvez pas supprimer votre propre compte.")

        if not self.request.user.is_super_admin:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Seul le Super Administrateur peut supprimer des utilisateurs.")

        instance.delete()


class SuperAdminUserListView(generics.ListAPIView):

    queryset = User.objects.all()
    serializer_class = UserListSerializer
    permission_classes = [IsSuperAdmin]

    def get_queryset(self):

        queryset = User.objects.all()

        role = self.request.query_params.get('role', None)
        is_active = self.request.query_params.get('is_active', None)
        search = self.request.query_params.get('search', None)

        if role:
            queryset = queryset.filter(role=role.upper())

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')

        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(email__icontains=search) |
                Q(username__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search)
            )

        return queryset.order_by('-date_joined')


class SuperAdminStatsView(APIView):

    permission_classes = [IsSuperAdmin]

    def get(self, request):
        from django.db.models import Count

        stats = {
            'total_users': User.objects.count(),
            'super_admins': User.objects.filter(role='SUPER_ADMIN').count(),
            'admins': User.objects.filter(role='ADMIN').count(),
            'members': User.objects.filter(role='MEMBER').count(),
            'active_users': User.objects.filter(is_active=True).count(),
            'inactive_users': User.objects.filter(is_active=False).count(),
            'recent_users': User.objects.order_by('-date_joined')[:5].values(
                'id', 'username', 'email', 'role', 'date_joined'
            )
        }

        return Response(stats)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def current_user(request):

    serializer = UserSerializer(request.user)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def check_role(request):

    return Response({
        'role': request.user.role,
        'is_admin': request.user.is_admin,
        'is_member': request.user.is_member,
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def check_permissions(request):

    return Response({
        'role': request.user.role,
        'is_super_admin': request.user.is_super_admin,
        'is_admin': request.user.is_admin,
        'is_member': request.user.is_member,
        'permissions': {
            'can_create_admin': request.user.is_super_admin,
            'can_manage_users': request.user.is_admin,
            'can_view_dashboard': request.user.is_authenticated,
        }
    })


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def change_email(request):

    user = request.user
    current_password = request.data.get('current_password')
    new_email = request.data.get('new_email')

    if not current_password:
        return Response(
            {'message': 'Le mot de passe actuel est requis'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not new_email:
        return Response(
            {'message': 'Le nouvel email est requis'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not user.check_password(current_password):
        return Response(
            {'message': 'Mot de passe actuel incorrect'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if user.email.lower() == new_email.lower():
        return Response(
            {'message': 'Le nouvel email doit être différent de l\'email actuel'},
            status=status.HTTP_400_BAD_REQUEST
        )

    from django.contrib.auth import get_user_model
    User = get_user_model()

    if User.objects.filter(email__iexact=new_email).exists():
        return Response(
            {'message': 'Cet email est déjà utilisé par un autre compte'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        with transaction.atomic():
            old_email = user.email
            user.email = new_email
            user.save(update_fields=['email'])

            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Email changed for user {user.id}: {old_email} -> {new_email}")

        return Response(
            {
                'message': 'Email modifié avec succès. Veuillez vous reconnecter.',
                'new_email': new_email
            },
            status=status.HTTP_200_OK
        )

    except Exception as e:
        return Response(
            {'message': f'Erreur lors de la modification de l\'email: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )