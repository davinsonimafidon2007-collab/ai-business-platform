# Preparación operativa antes de depender de la app

Este documento recoge los controles que no pueden certificarse solo desde el
checkout local.

## Dependencias

La primera etapa compatible mantiene Capacitor 6 y fija:

- `@capacitor/cli`, `@capacitor/core`, `@capacitor/android`: `6.2.4`;
- `firebase`: `12.19.0`.

No se deben ejecutar migraciones mayores de Capacitor, Firebase, Zod o
`next-pwa/Workbox` con `npm audit fix --force`. Cada etapa debe pasar, usando
Node 22:

```text
npm ci
npm audit
npm run lint
npm run test:run
npm run build
npm run cap:sync:android
cd android && gradlew.bat assembleDebug
```

El audit remoto y una instalación limpia requieren acceso al registry npm. El
resultado de una instalación parcial o ejecutada con Node 24/26 no certifica
la matriz soportada por el proyecto.

## CI remoto

`gh run list` requiere autenticación (`gh auth login` o `GH_TOKEN`). Mientras
GitHub Actions muestre `action_required`, no debe considerarse verificado el
commit aunque las comprobaciones locales pasen. Revisar, con acceso de
administrador del repositorio:

1. aprobación de workflows de terceros y permisos de Actions;
2. secretos/variables requeridos por los jobs de deploy y mobile release;
3. runners y límites de minutos;
4. ejecución de `ci.yml` en la punta actual y conservación del artefacto de
   logs si vuelve a fallar.

## Acceso de la aplicación

`AUTH_DISABLED=true` convierte a cualquier persona con acceso de red en el
administrador local. Antes de exponer la API o frontend a Internet, publicar
solo detrás de Tailscale/VPN, una red doméstica aislada o una barrera privada
equivalente. No abrir puertos públicos ni asumir que `APP_MODE=personal`
protege el servicio.

## Compra simulada

La prueba debe usar anuncios reales obtenidos con acceso autorizado. Guardar
para cada anuncio la URL, fecha/hora, moneda, precio, kilometraje y proveedor;
contrastar por separado transporte, IEDMT/IVA/registro, reparación y precio de
venta con cotizaciones o fuentes externas. El resultado debe quedar marcado
como simulación y no como beneficio garantizado. Revalidar `mobile.de` solo si
la operación necesita esa fuente; no intentar evadir controles anti-bot. Una
integración OpenClaw necesita una instancia real y credenciales propias.

## AAB, firma y backup

Antes de depender de la app:

1. comprobar el certificado del AAB con `apksigner verify --print-certs` y
   comparar el fingerprint con el certificado registrado en Play Console;
2. instalar el AAB/APK en un dispositivo limpio;
3. instalar una actualización sobre una versión previa y verificar migración,
   sesión local y datos offline;
4. ejecutar backup y restore en una base de prueba y comprobar conteos,
   relaciones y archivos de inspección;
5. conservar keystore, alias y contraseñas únicamente en el gestor de secretos
   de la cuenta Play/CI. Nunca commitear `keystore.properties` ni el keystore.

Sin la cuenta Play, el AAB y un backup real no es posible certificar firma,
actualización ni restauración desde este repositorio.
