from django.db.models import *
from django.db import transaction
from app_escolar_backend.serializers import *
from app_escolar_backend.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from django.contrib.auth.models import Group

class AlumnosAll(generics.CreateAPIView):
    #Obtener todos los maestros
    # Necesita permisos de autenticación de usuario para poder acceder a la petición
    permission_classes = (permissions.IsAuthenticated,)
    def get(self, request, *args, **kwargs):
        alumnos = Alumnos.objects.filter(user__is_active=True).order_by("id")
        lista = AlumnosSerializer(alumnos, many=True).data
        return Response(lista, 200)

class AlumnosView(generics.CreateAPIView):

    # Permisos por metodo (sobrescribe el comportamiento default)
    # Verifica que el usuario este autenticado para las peticiones GET, PUT y DELETE
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return[] #POST no requiere autenticacion

    # Obtener un alumno específico por su ID
    def get(self, request, *args, **kwargs):
        alumno_id = request.GET.get("id") or request.query_params.get("id")
        alumno = Alumnos.objects.filter(id=alumno_id, user__is_active=True).first()
        if not alumno:
            return Response({"message": "Alumno no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AlumnosSerializer(alumno)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request, *args, **kwargs):


        # Serializamos los datos de autentificacion del alumno para volverlo de nuevo JSON
        user = UserSerializer(data=request.data)
        if user.is_valid():
            #Grabar datos del usuario --- esto va en la tabla authUser
            role = request.data['rol']
            first_name = request.data['first_name']
            last_name = request.data['last_name']
            email = request.data['email']
            password = request.data['password']

            # Valida si existe el usuario o el email registrado
            existing_user = User.objects.filter(email=email).first()

            if existing_user:
                return Response({"message":"Usuario "+email+", ya esta registrado"},400)

            # Función para mandar a registrar a la BD
            user = User.objects.create( username = email,
                                        email = email,
                                        first_name = first_name,
                                        last_name = last_name,
                                        is_active = 1)

            # Sentencia para mandar a guardar a la BD
            user.save()
            # Cifrar la contraseña
            user.set_password(password)
            # Volver a guardar
            user.save()

            # Se guardan en la base de datos el tipo de rol
            group, created = Group.objects.get_or_create(name=role)
            group.user_set.add(user)
            user.save()

            # Almacenar los datos adicionales del alumno
            alumno = Alumnos.objects.create(user=user,
                                                   matricula= request.data["matricula"],
                                                   fecha_nacimiento= request.data["fecha_nacimiento"],
                                                   curp= request.data["curp"].upper(),
                                                   rfc= request.data["rfc"].upper(),
                                                   edad= request.data["edad"],
                                                   telefono= request.data["telefono"],
                                                   ocupacion= request.data["ocupacion"])
            alumno.save()
            
            return Response({"Alumno creado correctamente": alumno.id }, 201)

        return Response(user.errors, status=status.HTTP_400_BAD_REQUEST)

    # Actualizar datos de un alumno específico por su ID
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        alumno_id = request.data.get("id") or request.GET.get("id")
        alumno = Alumnos.objects.filter(id=alumno_id, user__is_active=True).first()
        if not alumno:
            return Response({"message": "Alumno no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        user = alumno.user
        user.first_name = request.data.get("first_name", user.first_name)
        user.last_name = request.data.get("last_name", user.last_name)
        user.save()

        alumno.matricula = request.data.get("matricula", alumno.matricula)
        alumno.fecha_nacimiento = request.data.get("fecha_nacimiento", alumno.fecha_nacimiento)
        if "curp" in request.data and request.data["curp"]:
            alumno.curp = request.data["curp"].upper()
        if "rfc" in request.data and request.data["rfc"]:
            alumno.rfc = request.data["rfc"].upper()
        alumno.edad = request.data.get("edad", alumno.edad)
        alumno.telefono = request.data.get("telefono", alumno.telefono)
        alumno.ocupacion = request.data.get("ocupacion", alumno.ocupacion)
        alumno.save()

        return Response({"message": "Alumno actualizado correctamente"}, status=status.HTTP_200_OK)

    # Eliminar un alumno específico por su ID (petición DELETE)
    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        alumno_id = request.GET.get("id") or request.data.get("id")
        alumno = Alumnos.objects.filter(id=alumno_id).first()
        if not alumno:
            return Response({"message": "Alumno no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            alumno.user.delete()
            return Response({"details": "Alumno eliminado"}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"details": "Error al eliminar alumno"}, status=status.HTTP_400_BAD_REQUEST)
