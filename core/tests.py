from django.test import TestCase
from django.core.exceptions import ValidationError
from datetime import date

from .validators import (
    validar_correo,
    validar_matricula,
    validar_telefono
)

from .models import Instructor, Alumno, Curso, Inscripcion
from .services import inscribir_alumno, InscripcionError


class PruebasValidaciones(TestCase):
    """Pruebas de las validaciones personalizadas."""

    def test_telefono_valido(self):
        validar_telefono("4921234567")

    def test_telefono_invalido(self):
        with self.assertRaises(ValidationError):
            validar_telefono("492123")

    def test_matricula_invalida(self):
        with self.assertRaises(ValidationError):
            validar_matricula("12345")

    def test_correo_extension_invalida(self):
        with self.assertRaises(ValidationError):
            validar_correo("alumno@correo.xyz")


class PruebasInscripciones(TestCase):
    """Pruebas de las reglas de negocio de inscripciones."""

    def setUp(self):
        self.instructor = Instructor.objects.create(
            nombre="Instructor de Prueba",
            correo="instructor@test.com",
            especialidad="Python"
        )

        self.alumno = Alumno.objects.create(
            nombre="Alumno de Prueba",
            correo="alumno@test.com",
            matricula="20260001"
        )

        self.curso = Curso.objects.create(
            nombre="Curso de Testing",
            descripcion="Curso para pruebas automatizadas",
            fecha_inicio=date(2026, 12, 10),
            fecha_termino=date(2026, 12, 20),
            cupo_maximo=1,
            instructor=self.instructor
        )

    def test_inscripcion_exitosa(self):
        inscripcion = inscribir_alumno(
            self.alumno,
            self.curso.id
        )

        self.assertEqual(inscripcion.estado, Inscripcion.Estado.ACTIVA)
        self.assertEqual(self.curso.inscritos, 1)

    def test_evitar_inscripcion_duplicada(self):
        inscribir_alumno(self.alumno, self.curso.id)

        with self.assertRaises(InscripcionError):
            inscribir_alumno(self.alumno, self.curso.id)

    def test_evitar_superar_cupo_maximo(self):
        inscribir_alumno(self.alumno, self.curso.id)

        segundo_alumno = Alumno.objects.create(
            nombre="Segundo Alumno",
            correo="alumno2@test.com",
            matricula="20260002"
        )

        with self.assertRaises(InscripcionError):
            inscribir_alumno(segundo_alumno, self.curso.id)


from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import Instructor, Alumno, Curso

User = get_user_model()

class PruebasNavegacion(TestCase):
    """Pruebas de navegación e interfaz del sistema."""

    def setUp(self):
        # Crear instructor para las pruebas
        self.instructor = Instructor.objects.create(
            nombre="Instructor Testing",
            correo="instructor2@test.com",
            especialidad="Python"
        )

        # Crear un curso
        self.curso = Curso.objects.create(
            nombre="Curso de Django Testing",
            descripcion="Curso utilizado para pruebas",
            fecha_inicio="2026-12-10",
            fecha_termino="2026-12-20",
            cupo_maximo=10,
            instructor=self.instructor
        )

    def test_pagina_principal_carga(self):
        """CP-08: Verificar que la página principal cargue."""

        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)

    def test_listado_cursos_carga(self):
        """CP-09: Verificar que se pueda consultar el catálogo."""

        response = self.client.get(reverse('lista_cursos'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.curso.nombre)

    def test_detalle_curso_carga(self):
        """CP-10: Verificar que se pueda consultar un curso."""

        response = self.client.get(
            reverse('detalle_curso', args=[self.curso.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.curso.nombre)

    def test_perfil_requiere_autenticacion(self):
        """CP-11: El perfil no debe permitir acceso anónimo."""

        response = self.client.get(reverse('perfil'))

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('perfil')}"
        )

    def test_mis_inscripciones_requiere_autenticacion(self):
        """CP-12: Las inscripciones personales requieren sesión."""

        response = self.client.get(
            reverse('mis_inscripciones')
        )

        self.assertEqual(response.status_code, 302)


class PruebasCRUDCursos(TestCase):
    """Pruebas de creación, modificación y eliminación de cursos."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="admin@test.com",
            email="admin@test.com",
            password="AdminTest2026!"
        )

        self.usuario = User.objects.create_user(
            username="usuario@test.com",
            email="usuario@test.com",
            password="UsuarioTest2026!"
        )

        self.instructor = Instructor.objects.create(
            nombre="Instructor CRUD",
            correo="crud@test.com",
            especialidad="Python"
        )

        self.curso = Curso.objects.create(
            nombre="Curso Original",
            descripcion="Curso de prueba",
            fecha_inicio="2026-12-10",
            fecha_termino="2026-12-20",
            cupo_maximo=10,
            instructor=self.instructor
        )

    def datos_curso(self, nombre):
        return {
            "nombre": nombre,
            "descripcion": "Curso utilizado para testing",
            "fecha_inicio": "2026-12-10",
            "fecha_termino": "2026-12-20",
            "cupo_maximo": 15,
            "estado": "activo",
            "instructor": self.instructor.pk,
        }

    def test_crear_curso(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("crear_curso"),
            self.datos_curso("Curso Nuevo")
        )

        self.assertRedirects(response, reverse("lista_cursos"))
        self.assertTrue(
            Curso.objects.filter(nombre="Curso Nuevo").exists()
        )

    def test_editar_curso(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("editar_curso", args=[self.curso.pk]),
            self.datos_curso("Curso Modificado")
        )

        self.assertRedirects(response, reverse("lista_cursos"))

        self.curso.refresh_from_db()
        self.assertEqual(self.curso.nombre, "Curso Modificado")

    def test_eliminar_curso(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("eliminar_curso", args=[self.curso.pk])
        )

        self.assertRedirects(response, reverse("lista_cursos"))
        self.assertFalse(
            Curso.objects.filter(pk=self.curso.pk).exists()
        )

    def test_usuario_normal_no_puede_crear_cursos(self):
        self.client.force_login(self.usuario)

        response = self.client.get(reverse("crear_curso"))

        self.assertRedirects(response, reverse("home"))
        self.assertEqual(Curso.objects.count(), 1)


class PruebasRegistroAutenticacion(TestCase):
    """Pruebas de registro de usuarios e inicio de sesión."""

    def datos_registro(self, **cambios):
        datos = {
            "nombre": "Alumno Testing",
            "correo": "alumno.testing@gmail.com",
            "telefono": "4921234567",
            "tipo": "alumno",
            "matricula": "20261234",
            "password1": "Xy!9Qv#2Lm$7Ra",
            "password2": "Xy!9Qv#2Lm$7Ra",
        }
        datos.update(cambios)
        return datos

    def test_registro_alumno_exitoso(self):
        """CP-17: Registrar un alumno correctamente."""

        response = self.client.post(
            reverse("registro"),
            self.datos_registro()
        )

        self.assertRedirects(response, reverse("home"))

        self.assertTrue(
            User.objects.filter(
                username="alumno.testing@gmail.com"
            ).exists()
        )

        self.assertTrue(
            Alumno.objects.filter(
                correo="alumno.testing@gmail.com"
            ).exists()
        )

        # Comprobar que el usuario inició sesión automáticamente
        usuario = User.objects.get(
            username="alumno.testing@gmail.com"
        )

        self.assertEqual(
            str(self.client.session["_auth_user_id"]),
            str(usuario.pk)
        )

    def test_rechazar_correo_duplicado(self):
        """CP-18: Impedir registrar un correo existente."""

        User.objects.create_user(
            username="alumno.testing@gmail.com",
            email="alumno.testing@gmail.com",
            password="OtraClave2026!"
        )

        response = self.client.post(
            reverse("registro"),
            self.datos_registro()
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Alumno.objects.filter(
                correo="alumno.testing@gmail.com"
            ).exists()
        )

        self.assertIn(
            "correo",
            response.context["form"].errors
        )

    def test_rechazar_contrasenas_diferentes(self):
        """CP-19: Impedir el registro si las contraseñas no coinciden."""

        datos = self.datos_registro(
            password2="OtraClave2026!"
        )

        response = self.client.post(
            reverse("registro"),
            datos
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "password2",
            response.context["form"].errors
        )

        self.assertFalse(
            User.objects.filter(
                username="alumno.testing@gmail.com"
            ).exists()
        )

    def test_login_con_credenciales_incorrectas(self):
        """CP-20: Rechazar credenciales incorrectas."""

        User.objects.create_user(
            username="alumno.testing@gmail.com",
            email="alumno.testing@gmail.com",
            password="ClaveCorrecta2026!"
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": "alumno.testing@gmail.com",
                "password": "ClaveIncorrecta2026!"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class PruebasReglasNegocio(TestCase):
    """Pruebas de validaciones e integridad de los modelos."""

    def setUp(self):
        self.instructor = Instructor.objects.create(
            nombre="Instructor de Calidad",
            correo="calidad@test.com",
            especialidad="Testing"
        )

        self.alumno = Alumno.objects.create(
            nombre="Alumno Calidad",
            correo="calidad.alumno@test.com",
            matricula="20261234",
            telefono="4921234567"
        )

        self.curso = Curso.objects.create(
            nombre="Curso de Calidad",
            descripcion="Pruebas de reglas de negocio",
            fecha_inicio="2026-12-10",
            fecha_termino="2026-12-20",
            cupo_maximo=2,
            instructor=self.instructor
        )

    def test_matricula_invalida(self):
        """CP-21: Rechazar matrícula con menos de ocho dígitos."""
        with self.assertRaises(ValidationError):
            validar_matricula("123456")

    def test_telefono_invalido(self):
        """CP-22: Rechazar teléfono con caracteres no numéricos."""
        with self.assertRaises(ValidationError):
            validar_telefono("492ABC4567")

    def test_correo_extension_invalida(self):
        """CP-23: Rechazar correo con extensión no permitida."""
        with self.assertRaises(ValidationError):
            validar_correo("alumno@correo.xyz")

    def test_fecha_termino_anterior_inicio(self):
        """CP-24: Impedir que un curso termine antes de iniciar."""
        curso = Curso(
            nombre="Curso Fechas",
            descripcion="Prueba de fechas",
            fecha_inicio="2026-12-20",
            fecha_termino="2026-12-10",
            cupo_maximo=5,
            instructor=self.instructor
        )

        with self.assertRaises(ValidationError) as contexto:
            curso.full_clean()

        self.assertIn(
            "fecha_termino",
            contexto.exception.message_dict
        )

    def test_reducir_cupo_por_debajo_de_inscritos(self):
        """CP-25: Impedir reducir el cupo por debajo de inscritos."""

        segundo_alumno = Alumno.objects.create(
            nombre="Segundo Alumno",
            correo="segundo@test.com",
            matricula="20261235"
        )

        Inscripcion.objects.create(
            alumno=self.alumno,
            curso=self.curso
        )

        Inscripcion.objects.create(
            alumno=segundo_alumno,
            curso=self.curso
        )

        self.curso.cupo_maximo = 1

        with self.assertRaises(ValidationError) as contexto:
            self.curso.full_clean()

        self.assertIn(
            "cupo_maximo",
            contexto.exception.message_dict
        )

    def test_curso_cancelado_no_acepta_inscripcion(self):
        """CP-26: Impedir inscripciones en cursos cancelados."""

        self.curso.estado = Curso.Estado.CANCELADO
        self.curso.save()

        inscripcion = Inscripcion(
            alumno=self.alumno,
            curso=self.curso
        )

        with self.assertRaises(ValidationError):
            inscripcion.full_clean()

    def test_curso_cerrado_no_acepta_inscripcion(self):
        """CP-27: Impedir inscripciones en cursos cerrados."""

        self.curso.estado = Curso.Estado.CERRADO
        self.curso.save()

        inscripcion = Inscripcion(
            alumno=self.alumno,
            curso=self.curso
        )

        with self.assertRaises(ValidationError):
            inscripcion.full_clean()

    def test_inscripcion_duplicada(self):
        """CP-28: Impedir dos inscripciones del mismo alumno al curso."""

        Inscripcion.objects.create(
            alumno=self.alumno,
            curso=self.curso
        )

        duplicada = Inscripcion(
            alumno=self.alumno,
            curso=self.curso
        )

        with self.assertRaises(ValidationError):
            duplicada.full_clean()