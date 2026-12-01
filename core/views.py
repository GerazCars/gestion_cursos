from django.contrib import messages
from django.http import FileResponse, Http404
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.db.models import Count, F, Q


from django.views import View
from django.views.generic import (
    CreateView, DeleteView, DetailView, FormView,
    ListView, TemplateView, UpdateView,
)

from .forms import (
    AlumnoForm, CambioPasswordForm, CursoForm, EvidenciaForm,
    InscripcionAdminForm, InstructorForm, LoginForm, PerfilAlumnoForm,
    PerfilInstructorForm, RegistroForm,
)
from .mixins import (
    AdminOInstructorDelCursoMixin, AdminRequiredMixin,
    EliminarConMensajeMixin, TituloMixin, es_admin,
)
from .models import Alumno, Curso, Inscripcion, Instructor
from .services import InscripcionError, cancelar_inscripcion, inscribir_alumno

# ---------- Inicio y autenticación ----------

class HomeView(TemplateView):
    template_name = 'core/home.html'


class RegistroView(FormView):
    template_name = 'core/registro.html'
    form_class = RegistroForm
    success_url = reverse_lazy('home')

    def dispatch(self, request, *args, **kwargs):
        # Un usuario con sesión iniciada no necesita registrarse
        if request.user.is_authenticated:
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(
            self.request,
            f'Bienvenido(a), {user.first_name}. Tu cuenta fue creada correctamente.',
        )
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'No se pudo crear la cuenta. Revisa los campos marcados.')
        return super().form_invalid(form)


class InicioSesionView(SuccessMessageMixin, LoginView):
    template_name = 'core/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = True
    success_message = 'Sesión iniciada correctamente.'

class CambiarPasswordView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'core/cambiar_password.html'
    form_class = CambioPasswordForm
    success_url = reverse_lazy('home')

    def form_valid(self, form):
        response = super().form_valid(form)
        perfil = (
            getattr(self.request.user, 'alumno', None)
            or getattr(self.request.user, 'instructor', None)
        )
        if perfil and perfil.debe_cambiar_password:
            perfil.debe_cambiar_password = False
            perfil.save(update_fields=['debe_cambiar_password'])
        messages.success(self.request, 'Contraseña actualizada correctamente.')
        return response

# ---------- Instructores (solo administradores) ----------

class InstructorListView(AdminRequiredMixin, ListView):
    model = Instructor
    template_name = 'core/instructor_list.html'
    context_object_name = 'instructores'


class InstructorCreateView(AdminRequiredMixin, TituloMixin, SuccessMessageMixin, CreateView):
    model = Instructor
    form_class = InstructorForm
    template_name = 'core/form.html'
    success_url = reverse_lazy('lista_instructores')
    success_message = 'Instructor creado correctamente.'
    titulo = 'Nuevo instructor'


class InstructorUpdateView(AdminRequiredMixin, TituloMixin, SuccessMessageMixin, UpdateView):
    model = Instructor
    form_class = InstructorForm
    template_name = 'core/form.html'
    success_url = reverse_lazy('lista_instructores')
    success_message = 'Instructor actualizado correctamente.'
    titulo = 'Editar instructor'


class InstructorDeleteView(AdminRequiredMixin, TituloMixin, EliminarConMensajeMixin, DeleteView):
    model = Instructor
    template_name = 'core/confirmar_eliminar.html'
    success_url = reverse_lazy('lista_instructores')
    titulo = 'Eliminar instructor'
    mensaje_exito = 'Instructor eliminado correctamente.'
    mensaje_protegido = 'No se puede eliminar el instructor porque tiene cursos asignados.'


# ---------- Alumnos (solo administradores) ----------

class AlumnoListView(AdminRequiredMixin, ListView):
    model = Alumno
    template_name = 'core/alumno_list.html'
    context_object_name = 'alumnos'


class AlumnoCreateView(AdminRequiredMixin, TituloMixin, SuccessMessageMixin, CreateView):
    model = Alumno
    form_class = AlumnoForm
    template_name = 'core/form.html'
    success_url = reverse_lazy('lista_alumnos')
    success_message = 'Alumno creado correctamente.'
    titulo = 'Nuevo alumno'


class AlumnoUpdateView(AdminRequiredMixin, TituloMixin, SuccessMessageMixin, UpdateView):
    model = Alumno
    form_class = AlumnoForm
    template_name = 'core/form.html'
    success_url = reverse_lazy('lista_alumnos')
    success_message = 'Alumno actualizado correctamente.'
    titulo = 'Editar alumno'


class AlumnoDeleteView(AdminRequiredMixin, TituloMixin, EliminarConMensajeMixin, DeleteView):
    model = Alumno
    template_name = 'core/confirmar_eliminar.html'
    success_url = reverse_lazy('lista_alumnos')
    titulo = 'Eliminar alumno'
    mensaje_exito = 'Alumno eliminado correctamente.'


# ---------- Cursos ----------

class CursoListView(ListView):
    """Catálogo público de cursos con búsqueda y filtros (RF06 y RF12)."""
    model = Curso
    template_name = 'core/curso_list.html'
    context_object_name = 'cursos'

    def get_queryset(self):
        queryset = Curso.objects.select_related('instructor')
        q = self.request.GET.get('q', '').strip()
        estado = self.request.GET.get('estado', '')
        solo_disponibles = self.request.GET.get('disponibles') == '1'

        if q:
            queryset = queryset.filter(
                Q(nombre__icontains=q) | Q(instructor__nombre__icontains=q)
            )
        if estado in Curso.Estado.values:
            queryset = queryset.filter(estado=estado)
        if solo_disponibles:
            queryset = queryset.annotate(
                activas=Count(
                    'inscripciones',
                    filter=Q(inscripciones__estado=Inscripcion.Estado.ACTIVA),
                )
            ).filter(estado=Curso.Estado.ACTIVO, activas__lt=F('cupo_maximo'))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        q = self.request.GET.get('q', '').strip()
        estado = self.request.GET.get('estado', '')
        disponibles = self.request.GET.get('disponibles') == '1'
        context['q'] = q
        context['estado'] = estado
        context['disponibles'] = disponibles
        context['estados'] = Curso.Estado.choices
        context['hay_filtros'] = bool(q or estado or disponibles)
        return context

class CursoDetailView(DetailView):
    model = Curso
    template_name = 'core/curso_detail.html'
    context_object_name = 'curso'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        alumno = getattr(user, 'alumno', None)
        instructor = getattr(user, 'instructor', None)

        context['es_alumno'] = alumno is not None
        context['mi_inscripcion'] = None
        if alumno:
            context['mi_inscripcion'] = Inscripcion.objects.filter(
                alumno=alumno,
                curso=self.object,
                estado=Inscripcion.Estado.ACTIVA,
            ).first()
        context['puede_ver_inscritos'] = es_admin(user) or (
            instructor is not None and self.object.instructor_id == instructor.pk
        )
        return context


class CursoCreateView(AdminRequiredMixin, TituloMixin, SuccessMessageMixin, CreateView):
    model = Curso
    form_class = CursoForm
    template_name = 'core/form.html'
    success_url = reverse_lazy('lista_cursos')
    success_message = 'Curso creado correctamente.'
    titulo = 'Nuevo curso'


class CursoUpdateView(AdminRequiredMixin, TituloMixin, SuccessMessageMixin, UpdateView):
    model = Curso
    form_class = CursoForm
    template_name = 'core/form.html'
    success_url = reverse_lazy('lista_cursos')
    success_message = 'Curso actualizado correctamente.'
    titulo = 'Editar curso'


class CursoDeleteView(AdminRequiredMixin, TituloMixin, EliminarConMensajeMixin, DeleteView):
    model = Curso
    template_name = 'core/confirmar_eliminar.html'
    success_url = reverse_lazy('lista_cursos')
    titulo = 'Eliminar curso'
    mensaje_exito = 'Curso eliminado correctamente.'


# ---------- Inscripciones ----------

class InscribirseView(LoginRequiredMixin, View):
    """Solo acepta POST: el alumno autenticado se inscribe al curso."""

    def post(self, request, pk):
        curso = get_object_or_404(Curso, pk=pk)
        alumno = getattr(request.user, 'alumno', None)
        if alumno is None:
            messages.error(request, 'Solo los alumnos pueden inscribirse a un curso.')
            return redirect('detalle_curso', pk=curso.pk)
        try:
            inscribir_alumno(alumno, curso.pk)
        except InscripcionError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, f'Te inscribiste correctamente en "{curso.nombre}".')
            if not curso.tiene_cupo:
                messages.warning(request, 'Ocupaste el último lugar disponible de este curso.')
        return redirect('detalle_curso', pk=curso.pk)


class CancelarInscripcionView(LoginRequiredMixin, View):
    """Solo acepta POST: el alumno cancela su propia inscripción."""

    def post(self, request, pk):
        alumno = getattr(request.user, 'alumno', None)
        # Se filtra por alumno: nadie puede cancelar la inscripción de otra persona
        inscripcion = get_object_or_404(Inscripcion, pk=pk, alumno=alumno)
        try:
            cancelar_inscripcion(inscripcion)
        except InscripcionError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, 'Tu inscripción fue cancelada.')
        return redirect('detalle_curso', pk=inscripcion.curso_id)


class CursoInscritosView(LoginRequiredMixin, AdminOInstructorDelCursoMixin, DetailView):
    """Lista de alumnos inscritos: administradores o instructor del curso."""
    model = Curso
    template_name = 'core/curso_inscritos.html'
    context_object_name = 'curso'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['inscripciones'] = self.object.inscripciones.select_related('alumno')
        return context

class MisInscripcionesView(LoginRequiredMixin, ListView):
    """Pantalla 'Mis cursos' del alumno."""
    template_name = 'core/mis_inscripciones.html'
    context_object_name = 'inscripciones'

    def get_queryset(self):
        alumno = getattr(self.request.user, 'alumno', None)
        if alumno is None:
            return Inscripcion.objects.none()
        return Inscripcion.objects.filter(alumno=alumno).select_related('curso')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['es_alumno'] = getattr(self.request.user, 'alumno', None) is not None
        return context


class EvidenciaUpdateView(LoginRequiredMixin, TituloMixin, SuccessMessageMixin, UpdateView):
    """El alumno sube o reemplaza la evidencia de su propia inscripción activa."""
    model = Inscripcion
    form_class = EvidenciaForm
    template_name = 'core/form.html'
    success_url = reverse_lazy('mis_inscripciones')
    success_message = 'Evidencia guardada correctamente.'

    def get_queryset(self):
        # Solo las inscripciones activas del propio alumno; las demás dan 404
        alumno = getattr(self.request.user, 'alumno', None)
        if alumno is None:
            return Inscripcion.objects.none()
        return Inscripcion.objects.filter(alumno=alumno, estado=Inscripcion.Estado.ACTIVA)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Evidencia de "{self.object.curso.nombre}"'
        return context


class EvidenciaDescargaView(LoginRequiredMixin, View):
    """Muestra la evidencia solo al dueño, a un administrador o al instructor del curso."""

    def get(self, request, pk):
        inscripcion = get_object_or_404(
            Inscripcion.objects.select_related('alumno', 'curso'), pk=pk
        )
        user = request.user
        instructor = getattr(user, 'instructor', None)
        es_dueno = inscripcion.alumno.user_id == user.pk
        es_su_instructor = (
            instructor is not None
            and inscripcion.curso.instructor_id == instructor.pk
        )
        if not (es_dueno or es_su_instructor or es_admin(user)):
            messages.error(request, 'No tienes permiso para realizar esta acción.')
            return redirect('home')
        if not inscripcion.evidencia:
            raise Http404('Esta inscripción no tiene evidencia.')
        return FileResponse(inscripcion.evidencia.open('rb'))

class EvidenciaEliminarView(LoginRequiredMixin, View):
    """Solo acepta POST: el alumno elimina la evidencia de su propia inscripción activa."""

    def post(self, request, pk):
        alumno = getattr(request.user, 'alumno', None)
        # Se filtra por alumno y estado: nadie puede borrar la evidencia de otra persona
        inscripcion = get_object_or_404(
            Inscripcion, pk=pk, alumno=alumno, estado=Inscripcion.Estado.ACTIVA
        )
        if not inscripcion.evidencia:
            messages.error(request, 'Esta inscripción no tiene evidencia que eliminar.')
        else:
            # Borra el archivo del disco y deja el campo vacío
            inscripcion.evidencia.delete(save=True)
            messages.success(request, 'Evidencia eliminada correctamente.')
        return redirect('mis_inscripciones')

class PerfilView(LoginRequiredMixin, View):
    """Vista de perfil: el usuario ve y edita sus propios datos."""
    template_name = 'core/perfil.html'

    def get_perfil(self):
        user = self.request.user
        return getattr(user, 'alumno', None) or getattr(user, 'instructor', None)

    def get_form(self, perfil, data=None):
        if perfil is None:
            return None  # los administradores no tienen perfil editable
        form_class = PerfilAlumnoForm if isinstance(perfil, Alumno) else PerfilInstructorForm
        return form_class(data, instance=perfil)

    def mostrar(self, request, perfil, form):
        if isinstance(perfil, Alumno):
            rol = 'Alumno'
        elif perfil is not None:
            rol = 'Instructor'
        else:
            rol = 'Administrador'
        return render(request, self.template_name, {'perfil': perfil, 'form': form, 'rol': rol})

    def get(self, request):
        perfil = self.get_perfil()
        return self.mostrar(request, perfil, self.get_form(perfil))

    def post(self, request):
        perfil = self.get_perfil()
        if perfil is None:
            return redirect('perfil')
        form = self.get_form(perfil, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil actualizado correctamente.')
            return redirect('perfil')
        messages.error(request, 'No se pudo guardar. Revisa los campos marcados.')
        return self.mostrar(request, perfil, form)

class MisCursosInstructorView(LoginRequiredMixin, ListView):
    """El instructor consulta los cursos que imparte."""
    template_name = 'core/mis_cursos_instructor.html'
    context_object_name = 'cursos'

    def get_queryset(self):
        instructor = getattr(self.request.user, 'instructor', None)
        if instructor is None:
            return Curso.objects.none()
        return Curso.objects.filter(instructor=instructor)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['es_instructor'] = getattr(self.request.user, 'instructor', None) is not None
        return context

# ---------- Gestión de inscripciones (administrador) ----------

class InscripcionAdminListView(AdminRequiredMixin, ListView):
    template_name = 'core/inscripcion_list.html'
    context_object_name = 'inscripciones'

    def get_queryset(self):
        queryset = Inscripcion.objects.select_related('alumno', 'curso')
        q = self.request.GET.get('q', '').strip()
        curso = self.request.GET.get('curso', '')
        estado = self.request.GET.get('estado', '')
        if q:
            queryset = queryset.filter(
                Q(alumno__nombre__icontains=q) | Q(alumno__matricula__icontains=q)
            )
        if curso.isdigit():
            queryset = queryset.filter(curso_id=curso)
        if estado in Inscripcion.Estado.values:
            queryset = queryset.filter(estado=estado)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        q = self.request.GET.get('q', '').strip()
        curso = self.request.GET.get('curso', '')
        estado = self.request.GET.get('estado', '')
        context.update({
            'q': q,
            'curso_sel': curso,
            'estado': estado,
            'cursos': Curso.objects.all(),
            'estados': Inscripcion.Estado.choices,
            'hay_filtros': bool(q or curso or estado),
        })
        return context


class InscripcionAdminCreateView(AdminRequiredMixin, TituloMixin, FormView):
    """Inscribe a un alumno aplicando las mismas reglas que la inscripción del alumno."""
    form_class = InscripcionAdminForm
    template_name = 'core/form.html'
    success_url = reverse_lazy('lista_inscripciones')
    titulo = 'Nueva inscripción'

    def form_valid(self, form):
        try:
            inscribir_alumno(form.cleaned_data['alumno'], form.cleaned_data['curso'].pk)
        except InscripcionError as error:
            form.add_error(None, str(error))
            return self.form_invalid(form)
        messages.success(self.request, 'Inscripción creada correctamente.')
        return super().form_valid(form)


class InscripcionAdminEstadoView(AdminRequiredMixin, View):
    """Solo acepta POST: el administrador cancela o reactiva una inscripción."""
    accion = None  # 'cancelar' o 'reactivar'

    def post(self, request, pk):
        inscripcion = get_object_or_404(
            Inscripcion.objects.select_related('alumno', 'curso'), pk=pk
        )
        try:
            if self.accion == 'cancelar':
                cancelar_inscripcion(inscripcion)
                messages.success(request, 'Inscripción cancelada correctamente.')
            else:
                # Reactivar vuelve a aplicar todas las reglas (cupo, curso cancelado o cerrado)
                inscribir_alumno(inscripcion.alumno, inscripcion.curso_id)
                messages.success(request, 'Inscripción reactivada correctamente.')
        except InscripcionError as error:
            messages.error(request, str(error))
        return redirect('lista_inscripciones')


class InscripcionAdminDeleteView(AdminRequiredMixin, TituloMixin, EliminarConMensajeMixin, DeleteView):
    model = Inscripcion
    template_name = 'core/confirmar_eliminar.html'
    success_url = reverse_lazy('lista_inscripciones')
    titulo = 'Eliminar inscripción'
    mensaje_exito = 'Inscripción eliminada correctamente.'

    def form_valid(self, form):
        evidencia = self.object.evidencia
        response = super().form_valid(form)
        # Se borra también el archivo de evidencia del disco
        if evidencia:
            evidencia.delete(save=False)
        return response