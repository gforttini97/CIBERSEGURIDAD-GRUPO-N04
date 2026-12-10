# Flujo de trabajo ordenado con Git y GitHub

Para trabajar de forma ordenada con Git y GitHub (evitando conflictos y errores al subir código), lo ideal es seguir un **ciclo de trabajo diario**.

---

## 1. El flujo básico diario (trabajando en una sola rama, ej. `main`)

Sigue siempre este orden antes y después de programar:

### Paso A: Antes de empezar a trabajar (Actualizar tu copia local)
1. **Revisar en qué estado estás:**
   ```bash
   git status
   ```
   *(Verifica en qué rama estás y si dejaste cambios sin guardar de antes).*

2. **Traer los últimos cambios desde GitHub:**
   ```bash
   git pull origin main
   ```
   *¿Qué hace `git pull`?* Descarga los cambios nuevos que estén en GitHub (`fetch`) y los fusiona con tu código local (`merge`). Hacer esto **antes** de tocar código evita conflictos más adelante.

### Paso B: Mientras trabajas y al terminar (Guardar tus cambios localmente)
3. **Ver qué archivos modificaste:**
   ```bash
   git status
   ```
   *(Opcional: usa `git diff` para ver exactamente qué líneas cambiaste).*

4. **Preparar los archivos que quieres guardar (Staging):**
   ```bash
   git add archivo1.py archivo2.py
   # O para agregar todos los archivos modificados:
   git add .
   ```

5. **Crear un punto de guardado (Commit):**
   ```bash
   git commit -m "Descripción breve y clara de lo que hiciste"
   ```

### Paso C: Subir tus cambios a GitHub
6. **Volver a verificar si alguien subió algo mientras trabajabas (Buena práctica):**
   ```bash
   git pull --rebase origin main
   ```
   *(El flag `--rebase` pone tus nuevos commits justo "encima" de lo que hayan subido tus compañeros, manteniendo el historial limpio y lineal).*

7. **Enviar tus commits a GitHub:**
   ```bash
   git push origin main
   ```

---

## 2. El flujo profesional / en equipo (usando Ramas)

Si trabajas con más personas (o quieres mantener `main` intacto y seguro), **nunca trabajes directo sobre `main`**. Haz esto:

```bash
# 1. Asegúrate de estar en main y actualizado
git checkout main
git pull origin main

# 2. Crea una rama nueva para tu tarea y muévete a ella
git checkout -b feature/nueva-funcion

# 3. Trabaja normalmente, guarda y haz commit
git add .
git commit -m "Agrega validación de datos"

# 4. Sube TU rama a GitHub (la primera vez usa -u)
git push -u origin feature/nueva-funcion
```

Luego, en la web de GitHub abres un **Pull Request (PR)** para fusionar tu rama hacia `main`. Una vez aprobado y fusionado en GitHub, vuelves a tu `main` local (`git checkout main`) y haces `git pull origin main`.

---

## 3. ¿Qué pasa si necesito hacer `git pull`, pero tengo cambios a medio hacer?

Si intentas hacer `git pull` teniendo archivos modificados sin hacer commit, Git puede bloquearlo para no sobrescribir tu trabajo. Usa `git stash` (una "caja temporal"):

```bash
git stash              # 1. Guarda tus cambios actuales temporalmente y limpia tu carpeta
git pull origin main   # 2. Trae las actualizaciones de GitHub sin problemas
git stash pop          # 3. Recupera tus cambios encima del código ya actualizado
```

---

## Resumen rápido (Regla de oro)

> **`pull` antes de empezar ➔ editar código ➔ `status` ➔ `add` ➔ `commit` ➔ `pull --rebase` ➔ `push`**
