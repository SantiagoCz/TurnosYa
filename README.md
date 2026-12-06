# Proyecto Final  by SGMG Software.


## Levantar el proyecto

1. *** Clonar el repositorio ***
```bash
git clone https://github.com/SantiagoCz/TurnosYa
```

2. *** Variables de entorno ***
Por defecto y a modo de ejemplo hay una plantilla, para utilizarla con los datos que prefiera:

``` bash
cp .env.example .env
```


3. *** Para empezar el desarrollo ***

``` bash
pip install -r requirements.txt
```

4. *** Implementación de ruff ***

*** Solo verificar *** 
```bash
docker compose --profile dev run lint
```
***  Verificar y corregir ***
```bash
docker compose --profile dev run lint-fix
```


5. *** Para levantar el proyecto ***

Se asume que tenes el comando _docker compose_ disponible
```bash
docker compose watch
```

*watch* te permite desarrollar con los servicios de _db_ y _api_ sin preocuparte por lo que el desarrollo hace a la api directamente.

RNF-08 pendiente