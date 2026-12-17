from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.models.especialidad import Especialidad  # noqa: F401 (registra los mapeos)
from app.models.horario_atencion import HorarioAtencion  # noqa: F401
from app.models.paciente import Paciente
from app.models.profesional import Profesional
from app.models.turno import Turno  # noqa: F401
from app.models.usuario import Usuario

CLAVE = "clave12345"
HASH_CLAVE = hash_password(CLAVE)


class FakeSession:
    """Simula la Session: cuenta commits y rollbacks, y puede fallar al confirmar."""

    def __init__(self):
        self.commits = 0
        self.rollbacks = 0
        self.fallar_en_commit = False

    def commit(self):
        if self.fallar_en_commit:
            raise IntegrityError("INSERT", {}, Exception("duplicate key"))
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class RepositorioMemoria:
    def __init__(self):
        self.items = []
        self._proximo_id = 1

    def buscar_por_id(self, id_):
        return next((i for i in self.items if i.id == id_), None)

    def guardar(self, obj):
        if obj.id is None:
            obj.id = self._proximo_id
            self._proximo_id += 1
        if not any(i is obj for i in self.items):
            self.items.append(obj)
        return obj

    def eliminar(self, obj):
        self.items = [i for i in self.items if i is not obj]


class RepositorioMemoriaProfesionales(RepositorioMemoria):
    def buscar_por_usuario_id(self, usuario_id):
        return next((p for p in self.items if p.usuario_id == usuario_id), None)

    def listar(self, desde, cantidad, activo=None):
        datos = [p for p in self.items if activo is None or p.activo == activo]
        return datos[desde : desde + cantidad]

    def contar_activos_por_especialidad(self, especialidad_id):
        return sum(
            1
            for p in self.items
            if p.especialidad_id == especialidad_id and p.activo
        )


class RepositorioMemoriaEspecialidades(RepositorioMemoria):
    def buscar_por_nombre(self, nombre):
        return next(
            (e for e in self.items if e.nombre.casefold() == nombre.casefold()),
            None,
        )

    def listar(self, desde, cantidad, activo=None):
        datos = [e for e in self.items if activo is None or e.activo == activo]
        return datos[desde : desde + cantidad]


class RepositorioMemoriaHorarios(RepositorioMemoria):
    def listar_por_dia(self, profesional_id, dia_semana):
        return [
            h
            for h in self.items
            if h.profesional_id == profesional_id and h.dia_semana == dia_semana
        ]

    def listar_por_profesional(self, profesional_id):
        return [h for h in self.items if h.profesional_id == profesional_id]


class RepositorioMemoriaPacientes(RepositorioMemoria):
    def buscar_por_usuario_id(self, usuario_id):
        return next((p for p in self.items if p.usuario_id == usuario_id), None)

    def listar(self, desde, cantidad):
        return self.items[desde : desde + cantidad]


def usuario(email, rol, activo=True):
    return Usuario(email=email, password_hash=HASH_CLAVE, rol=rol, activo=activo)


def profesional_de(cuenta, especialidad_id, activo=True):
    profesional = Profesional(
        usuario_id=cuenta.id,
        especialidad_id=especialidad_id,
        nombre="Ana",
        apellido="Pérez",
        matricula="MP-1",
        duracion_turno_minutos=30,
        activo=activo,
    )
    profesional.usuario = cuenta  # en memoria no hay lazy loading
    return profesional


def paciente_de(cuenta, documento="30123456"):
    paciente = Paciente(
        usuario_id=cuenta.id,
        nombre="Juan",
        apellido="Gómez",
        documento=documento,
        telefono=None,
    )
    paciente.usuario = cuenta
    return paciente