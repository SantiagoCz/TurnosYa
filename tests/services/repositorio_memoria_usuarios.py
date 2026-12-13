from app.models.usuario import Usuario


class RepositorioMemoriaUsuarios:
    def __init__(self):
        self._datos: dict[int, Usuario] = {}
        self._siguiente_id = 1

    def buscar_por_id(self, usuario_id: int) -> Usuario | None:
        return self._datos.get(usuario_id)

    def buscar_por_email(self, email: str) -> Usuario | None:
        return next((u for u in self._datos.values() if u.email == email), None)

    def listar(
            self,
            desde: int,
            cantidad: int,
            rol: str | None = None,
            activo: bool | None = None,
    ) -> list[Usuario]:
        usuarios = list(self._datos.values())
        if rol is not None:
            usuarios = [u for u in usuarios if u.rol == rol]
        if activo is not None:
            usuarios = [u for u in usuarios if u.activo == activo]
        ordenados = sorted(usuarios, key=lambda u: u.id)
        return ordenados[desde: desde + cantidad]

    def guardar(self, usuario: Usuario) -> Usuario:
        if usuario.id is None:
            usuario.id = self._siguiente_id
            self._siguiente_id += 1
        self._datos[usuario.id] = usuario
        return usuario