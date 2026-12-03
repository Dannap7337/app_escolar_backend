from django.db.models import *
from django.db import transaction
from app_escolar_backend.serializers import *
from app_escolar_backend.models import *
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from django.contrib.auth.models import Group

class AdminAll(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    def get(self, request, *args, **kwargs):
        admin = Administradores.objects.filter(user__is_active = 1).order_by("id")
        lista = AdminSerializer(admin, many=True).data
        return Response(lista, 200)

class AdminView(generics.CreateAPIView):

    # Permisos por metodo (sobrescribe el comportamiento default)
    # Verifica que el usuario este autenticado para las peticiones GET, PUT y DELETE
    def get_permissions(self):
        if self.request.method in ['GET', 'PUT', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return[] #POST no requiere autenticacion

    # Obtener un administrador especifico por su ID
    def get(self, request, *args, **kwargs):
        admin = Administradores.objects.filter(id=request.GET.get("id"), user__is_active=1).first()
        if not admin:
            return Response({"message": "Administrador no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AdminSerializer(admin)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request, *args, **kwargs):

        # Serializamos los datos de autentificacion del administrador para volverlo de nuevo JSON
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

            # Almacenar los datos adicionales del administrador
            admin = Administradores.objects.create(user=user,
                                                   clave_admin= request.data["clave_admin"],
                                                   telefono= request.data["telefono"],
                                                   rfc= request.data["rfc"].upper(),
                                                   edad= request.data["edad"],
                                                   ocupacion= request.data["ocupacion"])
            admin.save()
            
            return Response({"Administrador creado correctamente": admin.id }, 201)

        return Response(user.errors, status=status.HTTP_400_BAD_REQUEST)

    #Actualizar datos de un administrador
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        admin = Administradores.objects.filter(id=request.data["id"], user__is_active=1).first()
        if not admin:
            return Response({"message": "Administrador no encontrado"}, status=status.HTTP_404_NOT_FOUND)

        user = admin.user

        # Actualizar los campos del usuario 
        user.first_name = request.data["first_name"]
        user.last_name = request.data["last_name"]
        
        # Guardamos los cambios del usuario
        user.save()

        # Actualizamos los campos del administrador
        admin.clave_admin = request.data["clave_admin"]
        admin.telefono = request.data["telefono"]
        admin.rfc = request.data["rfc"].upper()
        admin.edad = request.data["edad"]
        admin.ocupacion = request.data["ocupacion"]
        admin.save()

        return Response({"message": "Administrador actualizado correctamente"}, status=status.HTTP_200_OK)

    # Desactivar un administrador especifico por su ID
    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        admin_id = request.GET.get("id") or request.data.get("id")
        admin = Administradores.objects.filter(id=admin_id, user__is_active=1).first()
        if not admin:
            return Response({"message": "Administrador no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            admin.user.is_active = False
            admin.user.save()
            return Response({"details": "Administrador desactivado"}, 200)
        except Exception as e:
            return Response({"details": "Error al desactivar administrador"}, 400)
