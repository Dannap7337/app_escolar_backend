from django.db.models import *
from app_escolar_backend.serializers import *
from app_escolar_backend.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.authtoken.models import Token
from rest_framework.response import Response

class CustomAuthToken(ObtainAuthToken):

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data,
                                        context={'request': request})

        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        if user.is_active:

            # Obtener perfiles y roles del usuario
            roles = user.groups.all()
            role_names = []

            # Verificar si el usuario tiene un rol asociado
            for role in roles:
                role_names.append(role.name)

            # Si es un rol especifico asignamos la posicion 0
            role_names = role_names [0]

            # Generar token
            token, created = Token.objects.get_or_create(user=user)

            # Verificarl los roles de los usuarios
            
            if role_names == 'alumno':
                alumno = Alumnos.objects.filter(user=user).first()
                alumno = AlumnosSerializer(alumno).data
                alumno["token"] = token.key
                alumno["rol"] = "alumno"
                return Response(alumno,200)
            if role_names == 'maestro':
                maestro = Maestros.objects.filter(user=user).first()
                maestro = MaestrosSerializer(maestro).data
                maestro["token"] = token.key
                maestro["rol"] = "maestro"
                return Response(maestro)
            if role_names == 'administrador':
                user = UserSerializer(user, many=False).data
                user["token"] = token.key
                user["rol"] = "administrador"
                return Response(user)
            else:
                return Response({"details":"Forbidden"}, 403)

        return Response({}, status=status.HTTP_403_FORBIDDEN)


class Logout(generics.GenericAPIView):

    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request, *args, **kwargs):

        print("logout")
        user = request.user
        print(str(user))
        if user.is_active:
            token = Token.objects.get(user=user)
            token.delete()

            return Response({'logout':True})


        return Response({'logout': False})
