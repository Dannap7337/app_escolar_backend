import json
from django.db.models import *
from django.db import transaction
from app_escolar_backend.serializers import *
from app_escolar_backend.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from django.contrib.auth.models import Group
import json
from django.shortcuts import get_object_or_404
from app_escolar_backend.serializers import MaestrosSerializer 

class MaestrosAll(generics.CreateAPIView):
    #Obtener todos los maestros
    # Necesita permisos de autenticación de usuario para poder acceder a la petición
    permission_classes = (permissions.IsAuthenticated,)
    def get(self, request, *args, **kwargs):
        maestros = Maestros.objects.filter(user__is_active=True).order_by("id")
        lista = MaestrosSerializer(maestros, many=True).data
        return Response(lista, 200)

    
class MaestrosView(generics.CreateAPIView):

    # Permisos por metodo (sobrescribe el comportamiento default)
    # Verifica que el usuario este autenticado para las peticiones GET, PUT y DELETE
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return[] #POST no requiere autenticacion

    # Obtener un maestro específico por su ID
    def get(self, request, *args, **kwargs):
        maestro_id = request.GET.get("id") or request.query_params.get("id")
        maestro = Maestros.objects.filter(id=maestro_id, user__is_active=True).first()
        if not maestro:
            return Response({"message": "Maestro no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        data = MaestrosSerializer(maestro).data
        if isinstance(data, dict) and "materias_array" in data:
            try:
                data["materias_array"] = json.loads(data["materias_array"])
            except Exception:
                data["materias_array"] = []
        return Response(data, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request, *args, **kwargs):


        # Serializamos los datos de autentificacion del Maestro para volverlo de nuevo JSON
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

            # Almacenar los datos adicionales del maestro
            maestro = Maestros.objects.create(user=user,
                                                   id_trabajador= request.data["id_trabajador"],
                                                   fecha_nacimiento= request.data["fecha_nacimiento"],
                                                   telefono= request.data["telefono"],
                                                   rfc= request.data["rfc"].upper(),
                                                   cubiculo= request.data["cubiculo"],
                                                   area_investigacion= request.data["area_investigacion"],
                                                   materias_array= json.dumps(request.data["materias"]))
            maestro.save()
            
            return Response({"Maestro creado correctamente": maestro.id }, 201)

        return Response(user.errors, status=status.HTTP_400_BAD_REQUEST)

    # Actualizar datos de un maestro específico por su ID
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        maestro_id = request.data.get("id") or request.GET.get("id")
        maestro = Maestros.objects.filter(id=maestro_id, user__is_active=True).first()
        if not maestro:
            return Response({"message": "Maestro no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        user = maestro.user
        user.first_name = request.data.get("first_name", user.first_name)
        user.last_name = request.data.get("last_name", user.last_name)
        user.save()

        maestro.id_trabajador = request.data.get("id_trabajador", maestro.id_trabajador)
        maestro.fecha_nacimiento = request.data.get("fecha_nacimiento", maestro.fecha_nacimiento)
        maestro.telefono = request.data.get("telefono", maestro.telefono)
        if "rfc" in request.data and request.data["rfc"]:
            maestro.rfc = request.data["rfc"].upper()
        maestro.cubiculo = request.data.get("cubiculo", maestro.cubiculo)
        maestro.area_investigacion = request.data.get("area_investigacion", maestro.area_investigacion)

        materias_entrada = request.data.get("materias", request.data.get("materias_array"))
        if materias_entrada is not None:
            if isinstance(materias_entrada, str):
                maestro.materias_array = materias_entrada
            else:
                maestro.materias_array = json.dumps(materias_entrada)

        maestro.save()
        return Response({"message": "Maestro actualizado correctamente"}, status=status.HTTP_200_OK)

    # Eliminar un maestro específico por su ID (petición DELETE)
    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        maestro_id = request.GET.get("id") or request.data.get("id")
        maestro = Maestros.objects.filter(id=maestro_id).first()
        if not maestro:
            return Response({"message": "Maestro no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            maestro.user.delete()
            return Response({"details": "Maestro eliminado"}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"details": "Error al eliminar maestro"}, status=status.HTTP_400_BAD_REQUEST)
