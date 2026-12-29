#!/usr/bin/env bash
# Sube a main el commit ya hecho. Termina en 1 si no lo logra: un workflow que no
# publico no puede quedar en verde. Lo prueba tests/test_subida_a_main.py.
espera="${ESPERA_SUBIDA:-3}"
for i in 1 2 3 4 5; do
  echo "Intento $i de subir a main..."
  if git fetch origin main; then
    # Si otro subio entre medio, este commit se pone encima. FETCH_HEAD y no
    # origin/main: el checkout de Actions no siempre actualiza esa referencia.
    if ! git merge --ff-only FETCH_HEAD && ! git rebase -X theirs FETCH_HEAD; then
      echo "::error::Conflicto al unir con main. Se aborta para no perder cambios remotos."
      git rebase --abort 2>/dev/null
      exit 1
    fi
    git push origin HEAD:main && exit 0
  fi
  [ "$i" -lt 5 ] && sleep $((i * espera))
done
echo "::error::No se pudo subir a main en 5 intentos: lo de esta corrida NO quedo publicado."
exit 1
