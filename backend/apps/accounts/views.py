from rest_framework import generics, status

from rest_framework.permissions import AllowAny

from rest_framework.response import Response

from rest_framework_simplejwt.views import TokenObtainPairView



from .permissions import IsAdmin

from .serializers import CustomTokenObtainPairSerializer, RegisterSerializer, UserSerializer





class RegisterView(generics.CreateAPIView):

    permission_classes = [AllowAny]

    serializer_class = RegisterSerializer



    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        return Response(

            {

                'message': 'User registered successfully.',

                'user': UserSerializer(user).data,

            },

            status=status.HTTP_201_CREATED,

        )





class AdminUserCreateView(generics.CreateAPIView):

    permission_classes = [IsAdmin]

    serializer_class = RegisterSerializer



    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)





class UserListView(generics.ListAPIView):

    permission_classes = [IsAdmin]

    serializer_class = UserSerializer



    def get_queryset(self):

        from django.contrib.auth import get_user_model

        return get_user_model().objects.select_related('profile').all()





class LoginView(TokenObtainPairView):

    permission_classes = [AllowAny]

    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        # Log incoming login attempts for debugging (avoid logging sensitive production data)
        try:
            username = request.data.get('username')
        except Exception:
            username = None
        print(f"[LOGIN ATTEMPT] username={username}")
        try:
            response = super().post(request, *args, **kwargs)
            print(f"[LOGIN SUCCESS] username={username} status={getattr(response, 'status_code', 'unknown')}")
            return response
        except Exception as exc:
            print(f"[LOGIN ERROR] username={username} error={exc}")
            raise

