"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getProceso,
  upsertProceso,
  updatePaso,
  updateAyudaFase,
  getProgresoProceso,
  type ImportProcess,
  type PasoUpdate,
  type AyudaFaseUpdate,
  type CheckboxItem,
} from "@/app/services/importProceso";
import { Button } from "@/app/components/ui/button";

/* ------------------------------------------------------------------ */
/* Contenido de los 9 pasos (fuente: interfaz VALKEN, pasos 1-9)      */
/* ------------------------------------------------------------------ */

type PasoConfig = {
  clave: string;
  etiqueta: string;
  descripcion: string;
  checkboxes: { id: string; texto: string }[];
  preguntasAleman: { es: string; de: string }[];
  alertas: string[];
  catalunya?: boolean;
};

const PASOS_IMPORTACION: PasoConfig[] = [
  {
    clave: "buscar",
    etiqueta: "1. Buscar el coche",
    descripcion:
      "Empieza por encontrarlo y descarta desde casa. Descartarlo allí te cuesta el viaje entero.",
    checkboxes: [
      { id: "portal", texto: "Has elegido el coche en mobile.de o AutoScout24" },
      { id: "vin", texto: "Tienes el número de bastidor (VIN)" },
      {
        id: "informe",
        texto: "Has sacado el informe de historial (carVertical, CARFAX o autoDNA)",
      },
      {
        id: "informe_limpio",
        texto: "Sabes que un informe limpio no lo prueba todo",
      },
      { id: "serie", texto: "El coche está de serie" },
      {
        id: "fotos_papeles",
        texto: "Tienes fotos de los dos papeles, los neumáticos y los bajos",
      },
      {
        id: "accidentes_escrito",
        texto: "Has preguntado por accidentes y te han contestado por escrito",
      },
      {
        id: "no_usa",
        texto: "No viene de Estados Unidos ni de fuera de Europa",
      },
    ],
    preguntasAleman: [
      { es: "¿Sigue disponible?", de: "Ist das Fahrzeug noch verfügbar?" },
      {
        es: "¿Me manda el número de bastidor y fotos de los papeles?",
        de: "Können Sie mir die Fahrgestellnummer und Fotos der Papiere schicken?",
      },
      {
        es: "¿Ha tenido algún accidente, aunque esté reparado?",
        de: "Hatte das Fahrzeug jemals einen Unfall, auch einen reparierten?",
      },
      {
        es: "¿Qué piezas se han repintado o cambiado?",
        de: "Welche Teile wurden nachlackiert oder ersetzt?",
      },
      {
        es: "¿Viene de Estados Unidos o de otro país?",
        de: "Ist das Fahrzeug ein US-Import oder ein Reimport aus einem anderen Land?",
      },
      {
        es: "¿Está totalmente de serie?",
        de: "Ist das Fahrzeug komplett im Originalzustand?",
      },
      { es: "¿Cuántos dueños ha tenido?", de: "Wie viele Vorbesitzer hatte das Fahrzeug?" },
      {
        es: "¿Los kilómetros son reales y se pueden demostrar?",
        de: "Ist der Kilometerstand original und nachweisbar?",
      },
      {
        es: "¿Tiene el libro de mantenimiento y facturas?",
        de: "Ist das Fahrzeug scheckheftgepflegt? Gibt es Rechnungen?",
      },
      {
        es: "¿Ha sido de alquiler, taxi o autoescuela?",
        de: "War das Fahrzeug ein Mietwagen, Taxi oder Fahrschulwagen?",
      },
      {
        es: "¿Tiene algún fallo o testigo encendido?",
        de: "Gibt es bekannte Mängel oder leuchten Warnlampen?",
      },
      { es: "¿Cuál es su último precio?", de: "Was ist Ihr letzter Preis?" },
    ],
    alertas: [
      "Te meten prisa o piden señal antes de enseñarte los papeles.",
      "El precio está muy por debajo del resto y nadie explica por qué.",
      "No te dejan ver el coche ni enviar a un perito.",
    ],
  },
  {
    clave: "probar",
    etiqueta: "2. Mirar y probar el coche",
    descripcion:
      "Aquí es donde más dinero se pierde. Tómate una hora, ve de día y sigue este orden: motor frío, carrocería, bajos y prueba.",
    checkboxes: [
      { id: "arranque_frio", texto: "Arrancas tú, con el motor frío" },
      {
        id: "bastidor_coincide",
        texto: "El bastidor coincide en el coche y en los papeles",
      },
      {
        id: "medidor_pintura",
        texto: "Has medido la pintura en todos los paneles",
      },
      {
        id: "faros_fecha",
        texto: "Las fechas de los faros cuadran con el año del coche",
      },
      {
        id: "huecos_iguales",
        texto: "Los huecos entre puertas, capó y aletas son iguales",
      },
      {
        id: "no_oxidado",
        texto: "No hay óxido serio en bajos, suspensión, frenos ni anclajes",
      },
      { id: "no_fugas", texto: "No hay fugas de aceite ni de agua" },
      {
        id: "neumáticos",
        texto: "Neumáticos: medida, desgaste y fecha",
      },
      {
        id: "embrague",
        texto: "El embrague no patina, o el automático cambia sin tirones",
      },
      {
        id: "probado_caliente",
        texto: "Lo has probado a fondo, ya caliente",
      },
      { id: "kilometros_cuadran", texto: "Los kilómetros cuadran" },
      {
        id: "diagnosis",
        texto: "Has pasado una máquina de diagnosis, o Carly con el móvil",
      },
    ],
    preguntasAleman: [
      { es: "¿Puedo arrancarlo en frío?", de: "Kann ich den Motor kalt starten?" },
      {
        es: "¿Puedo probarlo? ¿Está asegurado?",
        de: "Kann ich eine Probefahrt machen? Ist das Fahrzeug dabei versichert?",
      },
      { es: "¿Puedo medir la pintura?", de: "Darf ich die Lackdicke messen?" },
      {
        es: "¿Puedo pasarle la máquina de diagnosis?",
        de: "Darf ich das Fahrzeug mit einem Diagnosegerät auslesen?",
      },
      { es: "¿Puedo verlo en un elevador?", de: "Kann ich das Fahrzeug auf einer Hebebühne ansehen?" },
      {
        es: "¿Se han cambiado faros o cristales? ¿Por qué?",
        de: "Wurden Scheinwerfer oder Scheiben ersetzt? Warum?",
      },
      { es: "¿Gasta aceite o agua?", de: "Verbraucht der Motor Öl oder Kühlwasser?" },
      {
        es: "¿Cuándo se cambió la correa o la cadena?",
        de: "Wann wurde der Zahnriemen oder die Steuerkette gewechselt?",
      },
      {
        es: "¿Se ha reparado el embrague o el cambio?",
        de: "Wurde die Kupplung oder das Getriebe schon repariert?",
      },
      {
        es: "¿Qué tiempo tienen los neumáticos y los frenos?",
        de: "Wie alt sind die Reifen und die Bremsen?",
      },
      {
        es: "¿Puede venir un perito a mirarlo?",
        de: "Darf ein Gutachter das Fahrzeug vorher prüfen?",
      },
    ],
    alertas: [
      "No te dejan probarlo o arrancarlo tú.",
      "Hay pintura alta y nadie la explica.",
      "El óxido llega a partes que sujetan suspensión o frenos.",
    ],
  },
  {
    clave: "papeles",
    etiqueta: "3. Papeles en Alemania",
    descripcion:
      "En Alemania el coche tiene dos papeles, y necesitas los dos originales. Sin ellos, en España tienes un coche que no puedes matricular.",
    checkboxes: [
      { id: "teil_i", texto: "Teil I original (Zulassungsbescheinigung Teil I)" },
      {
        id: "teil_ii",
        texto: "Teil II original (Zulassungsbescheinigung Teil II)",
      },
      {
        id: "titular_venta",
        texto: "El titular del Teil II es quien vende, o hay una autorización",
      },
      { id: "coc", texto: "COC, el certificado de conformidad europeo" },
      {
        id: "tuv",
        texto: "Última ITV alemana (TÜV) en vigor",
      },
      {
        id: "libro_llaves",
        texto: "Libro de mantenimiento y dos llaves",
      },
    ],
    preguntasAleman: [
      {
        es: "¿Tiene el Teil I y el Teil II originales?",
        de: "Haben Sie Teil I und Teil II im Original?",
      },
      {
        es: "¿Quién figura como último titular en el Teil II?",
        de: "Wer steht als letzter Halter im Teil II?",
      },
      {
        es: "¿Tiene un poder o el contrato con el que compró el coche?",
        de: "Haben Sie eine Vollmacht oder den Ankaufsvertrag?",
      },
      { es: "¿Está el COC?", de: "Ist das COC-Papier (EG-Konformitätsbescheinigung) vorhanden?" },
      {
        es: "¿Tiene homologación europea?",
        de: "Hat das Fahrzeug eine EU-Typgenehmigung?",
      },
      { es: "¿Está el coche financiado?", de: "Ist das Fahrzeug noch finanziert?" },
      {
        es: "¿Está libre de embargos, deudas y derechos de otras personas?",
        de: "Ist das Fahrzeug frei von Pfändungen, Schulden und Rechten Dritten?",
      },
      {
        es: "¿Queda algún impuesto o tasa por pagar?",
        de: "Sind noch Steuern oder Gebühren für das Fahrzeug offen?",
      },
      { es: "¿Ha constado alguna vez como robado?", de: "Wurde das Fahrzeug jemals als gestohlen gemeldet?" },
      {
        es: "¿Está matriculado o ya dado de baja?",
        de: "Ist das Fahrzeug noch angemeldet oder schon abgemeldet?",
      },
      {
        es: "¿Hasta cuándo tiene el TÜV? ¿Está el informe?",
        de: "Bis wann ist der TÜV (HU) gültig? Haben Sie den Bericht?",
      },
      {
        es: "¿Vienen las dos llaves y el libro?",
        de: "Sind beide Schlüssel und das Serviceheft dabei?",
      },
    ],
    alertas: [
      "El Teil II no está (puede tenerlo un banco por financiación; no pagar hasta verlo).",
      "Te ofrecen solo fotocopias.",
      "Hay tachones o los datos no coinciden entre ambos papeles.",
    ],
  },
  {
    clave: "factura",
    etiqueta: "4. La factura",
    descripcion:
      "Hacienda y la DGT miran este papel. De lo que ponga depende que pagues un impuesto u otro. Corregirlo desde España es lento.",
    checkboxes: [
      {
        id: "empresa_datos",
        texto: "Nombre y dirección completos de la empresa (coincidentes con web y cuenta bancaria)",
      },
      { id: "tus_datos", texto: "Tus datos completos, iguales que en tu DNI" },
      {
        id: "datos_vehiculo",
        texto: "Bastidor, kilómetros y fecha de primera matriculación",
      },
      {
        id: "factura_datos",
        texto: "Número de factura, fecha y precio final",
      },
      {
        id: "letra_pequena",
        texto: "Has leído la letra pequeña y los asteriscos",
      },
      { id: "unfallfrei", texto: "Pone «unfallfrei» y lo que te hayan prometido" },
    ],
    preguntasAleman: [
      {
        es: "¿Vende la empresa o es por encargo de un cliente?",
        de: "Verkaufen Sie das Fahrzeug selbst oder im Kundenauftrag?",
      },
      {
        es: "¿Puede poner su número de IVA en la factura?",
        de: "Können Sie Ihre USt-IdNr. auf die Rechnung schreiben?",
      },
      {
        es: "¿La factura va por el § 25a?",
        de: "Ist die Rechnung nach § 25a UStG differenzbesteuert?",
      },
      {
        es: "¿Me manda antes el contrato por correo?",
        de: "Können Sie mir den Kaufvertrag vorab per E-Mail schicken?",
      },
      { es: "¿Qué garantía tengo?", de: "Welche Gewährleistung oder Garantie bekomme ich?" },
      {
        es: "¿Hay algún gasto más aparte del precio?",
        de: "Gibt es außer dem Kaufpreis noch weitere Kosten?",
      },
      {
        es: "Ponga por favor «sin accidentes» en la factura.",
        de: "Bitte schreiben Sie „unfallfrei“ in die Rechnung.",
      },
      {
        es: "Ponga por favor los kilómetros y el bastidor en la factura.",
        de: "Bitte schreiben Sie den Kilometerstand und die Fahrgestellnummer in die Rechnung.",
      },
      {
        es: "Ponga por favor los fallos conocidos en la factura.",
        de: "Bitte schreiben Sie alle bekannten Mängel in die Rechnung.",
      },
    ],
    alertas: [
      "Quieren poner un precio más bajo del que pagas.",
      "Pone «Export», «Händlergeschäft» o «ohne Gewährleistung» sin explicarlo (puede dejarte sin garantía).",
      "El IBAN no está a nombre de la empresa de la factura.",
    ],
  },
  {
    clave: "pagar_traer",
    etiqueta: "5. Pagar y traerlo",
    descripcion:
      "El dinero sale a la vez que entran los papeles, nunca antes. Y para circular necesitas placas y seguro válidos hasta tu casa.",
    checkboxes: [
      {
        id: "transferencia",
        texto: "Pagas por transferencia a la cuenta de la empresa",
      },
      {
        id: "papeles_originales",
        texto: "Recoges los originales al pagar",
      },
      {
        id: "placas_rojas",
        texto: "Si vienes conduciendo: placas de la franja ROJA (Ausfuhrkennzeichen) y seguro",
      },
      {
        id: "camion",
        texto: "Si viene en camión: seguro de transporte y fotos al cargar",
      },
      {
        id: "caducidad",
        texto: "Apunta la fecha en que caducan placas y seguro",
      },
    ],
    preguntasAleman: [
      {
        es: "¿Me lo reserva hasta que vaya a por él?",
        de: "Können Sie das Fahrzeug bis zur Abholung reservieren?",
      },
      {
        es: "¿Puedo pagar por transferencia a la cuenta de la empresa?",
        de: "Kann ich per Überweisung auf Ihr Firmenkonto bezahlen?",
      },
      {
        es: "¿Me dan todos los papeles originales al pagar?",
        de: "Bekomme ich bei der Bezahlung alle Originalpapiere?",
      },
      {
        es: "¿Pueden tramitar las placas de exportación?",
        de: "Können Sie die Ausfuhrkennzeichen besorgen?",
      },
      {
        es: "¿Cuánto cuestan las placas con el seguro y cuánto duran?",
        de: "Was kosten die Kennzeichen mit Versicherung, und wie lange sind sie gültig?",
      },
      { es: "¿Cuándo puedo recogerlo?", de: "Wann kann ich das Fahrzeug abholen?" },
      {
        es: "¿Puede recogerlo un transportista?",
        de: "Kann ein Spediteur das Fahrzeug bei Ihnen abholen?",
      },
    ],
    alertas: [
      "Te piden efectivo sin recibo.",
      "Te cambian el IBAN a última hora.",
    ],
  },
  {
    clave: "itv",
    etiqueta: "6. ITV en España",
    descripcion:
      "Esta ITV no es la normal. Identifica el coche y te da la ficha técnica española. Sin ella no puedes matricular.",
    checkboxes: [
      {
        id: "cita_itv",
        texto: "Cita para inspección previa a la matriculación",
      },
      {
        id: "documentos_itv",
        texto: "Llevas Teil I, Teil II, COC o ficha reducida, factura y DNI",
      },
      { id: "luces_frenos", texto: "Luces, neumáticos y frenos revisados" },
      {
        id: "neumáticos_coc",
        texto: "Los neumáticos son los del COC o equivalentes",
      },
      {
        id: "sin_modificaciones",
        texto: "Nada modificado: altura, muelles, lunas, escape, llantas",
      },
      {
        id: "otra_provincia",
        texto: "Si vas a otra provincia, sabes cómo llevar el coche",
      },
      {
        id: "ficha_espanola",
        texto: "Tienes la ficha técnica española",
      },
    ],
    preguntasAleman: [],
    alertas: [
      "Te ofrecen aprobar un coche que no cumple (es ilegal y el problema recae sobre el comprador).",
    ],
    catalunya: true,
  },
  {
    clave: "impuestos",
    etiqueta: "7. Impuestos",
    descripcion:
      "Se pagan antes de matricular. Si ya usas el coche en España sin haber pedido la matriculación, tienes 30 días para presentar el impuesto.",
    checkboxes: [
      {
        id: "modelo_576",
        texto: "Modelo 576, Impuesto de matriculación",
      },
      {
        id: "valor_tablas",
        texto: "El valor sale de las tablas oficiales, no de tu factura",
      },
      {
        id: "itp_particular",
        texto: "Si compraste a un particular: ITP de tu comunidad",
      },
      {
        id: "iva_nuevo",
        texto: "Si el coche tiene menos de 6 meses o menos de 6.000 km: IVA aquí",
      },
      {
        id: "justificantes",
        texto: "Guardas todos los justificantes de pago",
      },
    ],
    preguntasAleman: [],
    alertas: [
      "Alguien te propone declarar otro CO₂ u otro valor.",
    ],
  },
  {
    clave: "matricular",
    etiqueta: "8. Matricular en la DGT",
    descripcion:
      "Permiso de circulación y placas españolas. Se entrega la documentación completa en la DGT.",
    checkboxes: [
      { id: "documentacion_dgt", texto: "Documentación completa (factura, Teil I/II, ITV, justificante IEDMT, DNI)" },
      { id: "solicitud_matricula", texto: "Solicitud de matriculación en la DGT" },
      { id: "placas_españolas", texto: "Placas españolas asignadas" },
      { id: "permiso_circulacion", texto: "Permiso de circulación español recibido" },
      { id: "tarjeta_itv", texto: "Tarjeta de ITV española en regla" },
    ],
    preguntasAleman: [],
    alertas: [],
  },
  {
    clave: "placas_seguro",
    etiqueta: "9. Placas y seguro",
    descripcion:
      "El coche listo para circular en España con placas y seguro en vigor.",
    checkboxes: [
      { id: "placas_instaladas", texto: "Placas españolas instaladas" },
      { id: "seguro_vigente", texto: "Seguro en vigor" },
      { id: "documentacion_en_coche", texto: "Documentación en el coche" },
    ],
    preguntasAleman: [],
    alertas: [],
  },
];

/* ------------------------------------------------------------------ */
/* Utilidades                                                         */
/* ------------------------------------------------------------------ */

const copyToClipboard = async (text: string) => {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
};

const estadoDeCheckboxes = (cbs: { completado: boolean }[]): string => {
  if (cbs.length === 0) return "pendiente";
  if (cbs.every((cb) => cb.completado)) return "completado";
  return "en_curso";
};

/* ------------------------------------------------------------------ */
/* Componentes                                                        */
/* ------------------------------------------------------------------ */

function PreguntasAleman({
  preguntas,
  onCopy,
}: {
  preguntas: { es: string; de: string }[];
  onCopy: (de: string) => void;
}) {
  if (preguntas.length === 0) return null;
  return (
    <div className="mt-4 rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40">
      <h3 className="text-sm font-bold text-secondary-900 dark:text-secondary-100 mb-3">
        Pregúntaselo en alemán
      </h3>
      <div className="grid gap-2">
        {preguntas.map((p, i) => (
          <div
            key={i}
            className="flex items-center gap-2"
          >
            <button
              onClick={() => onCopy(p.de)}
              className="flex-1 text-left text-xs text-primary-600 underline underline-offset-4 hover:text-primary-400 dark:text-primary-400"
              title={`Copiar: ${p.de}`}
            >
              {p.es}
            </button>
            <span className="text-[10px] font-mono text-secondary-400">
              &quot;{p.de}&quot;
            </span>
          </div>
        ))}
        <p className="mt-2 text-[10px] text-secondary-400">
          Pulsa sobre cualquier pregunta para copiarla al portapapeles.
        </p>
      </div>
    </div>
  );
}

function AlertasPaso({ alertas }: { alertas: string[] }) {
  if (alertas.length === 0) return null;
  return (
    <div className="mt-3 rounded-lg border border-red-200 bg-red-50 p-3 dark:border-red-800 dark:bg-red-900/20">
      <h3 className="text-xs font-bold text-red-700 dark:text-red-400 mb-2">
        ⚠ Para si pasa esto
      </h3>
      <ul className="list-disc pl-4 text-sm text-red-600 dark:text-red-400 space-y-1">
        {alertas.map((a, i) => (
          <li key={i}>{a}</li>
        ))}
      </ul>
    </div>
  );
}

function PasoCard({
  paso,
  proceso,
  candidateId,
  queryClient,
  highlight,
}: {
  paso: PasoConfig;
  proceso: ImportProcess;
  candidateId: string;
  queryClient: ReturnType<typeof useQueryClient>;
  highlight?: boolean;
}) {
  const existente = proceso.pasos.find((p) => p.clave === paso.clave);
  const cbs = existente?.checkboxes ?? paso.checkboxes.map((cb) => ({ ...cb, completado: false }));
  const ayuda = existente ? proceso.ayuda_por_fase[paso.clave] ?? false : false;
  const [copiado, setCopiado] = useState<string | null>(null);

  const updatePasoMut = useMutation({
    mutationFn: (variables: {
      checkboxes: CheckboxItem[];
      estado: string;
    }) =>
      updatePaso(candidateId, paso.clave, {
        checkboxes: variables.checkboxes,
        estado: variables.estado,
      }),
    onSuccess: (data) => {
      queryClient.setQueryData<ImportProcess>(["import-proceso", candidateId], data);
    },
  });

  const updateAyudaMut = useMutation({
    mutationFn: () =>
      updateAyudaFase(candidateId, paso.clave, { necesita_ayuda: !ayuda }),
    onSuccess: (data) => {
      queryClient.setQueryData<ImportProcess>(["import-proceso", candidateId], data);
    },
  });

  const toggleCheckbox = (id: string) => {
    const next = cbs.map((cb) =>
      cb.id === id ? { ...cb, completado: !cb.completado } : cb
    );
    updatePasoMut.mutate({
      checkboxes: next,
      estado: estadoDeCheckboxes(next),
    });
    // Actualizar optimista en el query cache para respuesta inmediata
    queryClient.setQueryData<ImportProcess>(
      ["import-proceso", candidateId],
      (old) => {
        if (!old) return old;
        const pasos = old.pasos.map((p) =>
          p.clave === paso.clave
            ? { ...p, checkboxes: next, estado: estadoDeCheckboxes(next) }
            : p
        );
        return { ...old, pasos, progreso: 0 }; // se recalculará por el backend
      }
    );
  };

  const handleCopy = async (de: string) => {
    const ok = await copyToClipboard(de);
    setCopiado(de);
    setTimeout(() => setCopiado(null), 1500);
  };

  const completadas = cbs.filter((cb) => cb.completado).length;
  const total = cbs.length;
  const pct = total > 0 ? Math.round((completadas / total) * 100) : 0;

  return (
    <div
      className={`rounded-lg border p-5 mb-6 ${
        highlight
          ? "border-primary-500 bg-primary-50/30 dark:border-primary-400 dark:bg-primary-900/10 shadow-[0_0_0_2px_rgba(99,102,241,0.5)]"
          : "border-secondary-200 bg-secondary-50 dark:border-secondary-700 dark:bg-secondary-900/40"
      }`}
    >
      <div className="flex flex-wrap justify-between items-start mb-4 gap-4">
        <div>
          <h3 className="text-lg font-bold text-secondary-900 dark:text-secondary-100 mb-1">
            {paso.etiqueta}
          </h3>
          <p className="text-sm text-secondary-500 dark:text-secondary-400">
            {paso.descripcion}
          </p>
        </div>
        <div className="flex items-end gap-2">
          <div className="text-right">
            <div className="text-xs text-secondary-500">Progreso</div>
            <div className="text-lg font-bold text-secondary-900 dark:text-secondary-100">
              {pct}%
            </div>
          </div>
          <div className="w-24 bg-secondary-200 rounded-full h-2 dark:bg-secondary-700">
            <div
              className="bg-primary-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${pct}%` }}
            />
          </div>
          <BadgeEstado estado={existente?.estado ?? "pendiente"} />
        </div>
      </div>

      <div className="space-y-3 mb-4">
        {cbs.map((cb) => (
          <label
            key={cb.id}
            className="flex items-start gap-3 cursor-pointer select-none"
          >
            <input
              type="checkbox"
              checked={cb.completado}
              onChange={() => toggleCheckbox(cb.id)}
              disabled={updatePasoMut.isPending}
              className="rounded border-secondary-300 bg-secondary-50 text-primary-600 focus:ring-primary-500 dark:border-secondary-600 dark:bg-secondary-900 dark:text-primary-400"
            />
            <span className={`text-sm ${cb.completado ? "text-secondary-600 dark:text-secondary-300 line-through" : "text-secondary-700 dark:text-secondary-200"}`}>
              {cb.texto}
            </span>
          </label>
        ))}
      </div>

      <PreguntasAleman
        preguntas={paso.preguntasAleman}
        onCopy={handleCopy}
      />
      {copiado && (
        <p className="mt-2 text-xs text-green-600 dark:text-green-400">
          ¡Copiado al portapapeles!
        </p>
      )}
      <AlertasPaso alertas={paso.alertas} />

      <div className="mt-4 flex items-center gap-2">
        <input
          type="checkbox"
          checked={ayuda}
          onChange={() => updateAyudaMut.mutate()}
          disabled={updateAyudaMut.isPending}
          className="rounded border-secondary-300 bg-secondary-50 text-primary-600 focus:ring-primary-500 dark:border-secondary-600 dark:bg-secondary-900 dark:text-primary-400"
        />
        <label
          className="text-sm text-secondary-700 dark:text-secondary-200 cursor-pointer"
        >
          ¿Necesitas ayuda en esta fase?
        </label>
        {ayuda && (
          <span className="ml-2 text-xs font-medium text-blue-600 dark:text-blue-400">
            ✓ Ayuda solicitada
          </span>
        )}
      </div>

      {paso.catalunya && (
        <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 dark:border-amber-800 dark:bg-amber-900/20">
          <h3 className="text-xs font-bold text-amber-700 dark:text-amber-300 mb-1">
            Ojo si eres de Cataluña
          </h3>
          <p className="text-sm text-amber-600 dark:text-amber-400">
            Las ITV de Cataluña pueden tener saturación y demora en citas.
            Puedes pasarla en cualquier otra estación de España.
          </p>
        </div>
      )}
    </div>
  );
}

function BadgeEstado({ estado }: { estado: string }) {
  const config: Record<string, { color: string; dark: string }> = {
    pendiente: { color: "bg-secondary-100 text-secondary-500", dark: "dark:bg-secondary-800 dark:text-secondary-400" },
    en_curso: { color: "bg-blue-100 text-blue-700", dark: "dark:bg-blue-900/30 dark:text-blue-400" },
    completado: { color: "bg-green-100 text-green-700", dark: "dark:bg-green-900/30 dark:text-green-400" },
  };
  const c = config[estado] || config.pendiente;
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${c.color} ${c.dark}`}>
      {estado}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* Página principal                                                   */
/* ------------------------------------------------------------------ */

export default function ImportProcessSteps({
  candidateId,
}: {
  candidateId: string;
}) {
  const queryClient = useQueryClient();

  const { data: proceso, isLoading, isError, refetch } = useQuery({
    queryKey: ["import-proceso", candidateId],
    queryFn: () => getProceso(candidateId),
    retry: 1,
  });

  const upsertMut = useMutation({
    mutationFn: () => upsertProceso(candidateId, {}),
    onSuccess: (data) => {
      queryClient.setQueryData<ImportProcess>(["import-proceso", candidateId], data);
    },
  });

  useEffect(() => {
    if (!proceso && !isLoading) {
      upsertMut.mutate();
    }
  }, [proceso, isLoading, upsertMut]);

  const [stepToHighlight, setStepToHighlight] = useState<string | null>(null);
  const stepRef = useRef<Record<string, HTMLDivElement>>({});

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-2">
          <div className="h-8 w-24 animate-pulse rounded-full bg-secondary-200 dark:bg-secondary-700" />
          <div className="h-8 w-3/4 animate-pulse rounded-full bg-secondary-200 dark:bg-secondary-700" />
        </div>
        <div className="space-y-4">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="h-16 animate-pulse rounded-lg bg-secondary-200 dark:bg-secondary-700" />
          ))}
        </div>
      </div>
    );
  }

  if (isError || !proceso) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 dark:border-red-800 dark:bg-red-900/20">
        <p className="text-sm text-red-700 dark:text-red-400">
          No se pudo cargar el proceso de importación.
        </p>
        <Button variant="outline" size="sm" onClick={() => refetch()}>
          Reintentar
        </Button>
      </div>
    );
  }

  const pasosConConfig = PASOS_IMPORTACION.map((config) => ({
    ...config,
    existente: proceso.pasos.find((p) => p.clave === config.clave),
  }));

  const completados = PASOS_IMPORTACION.filter((p) => {
    const ex = proceso.pasos.find((x) => x.clave === p.clave);
    return ex?.estado === "completado";
  }).length;

  // --- Tarjeta "Te falta ahora": primer paso con checkboxes pendientes ---
  const pasoPendienteConfig = PASOS_IMPORTACION.find((p) => {
    const ex = proceso.pasos.find((x) => x.clave === p.clave);
    return ex && ex.estado !== "completado";
  });
  const pasoPendienteItem = pasosConConfig.find(
    (p) => p.clave === pasoPendienteConfig?.clave
  );
  const pendientesActuales =
    pasoPendienteItem?.existente?.checkboxes.filter((cb) => !cb.completado) ??
    (pasoPendienteConfig?.checkboxes.map((cb) => ({
      id: cb.id,
      texto: cb.texto,
      completado: false,
    })) ?? []);
  const irAPaso = (clave: string) => {
    setStepToHighlight(clave);
    setTimeout(() => {
      const el = stepRef.current[clave];
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 50);
  };

  // --- Tarjeta "Lo que te cuesta": gastos fijos del perfil España ---
  const GASTOS_FIJOS_ESTIMADOS = 2220; // transporte 1200 + matriculación 450 + ITV 90 + gestoría 280 + otros 200

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap justify-between items-start gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900 dark:text-secondary-100 mb-1">
            Proceso de importación (9 pasos)
          </h1>
          <p className="text-secondary-500 dark:text-secondary-400">
            Checklist de verificación por fase, preguntas para el vendedor en
            alemán y alertas de estafa. Complementa el expediente de documentos.
          </p>
        </div>
        <div className="flex items-end gap-3">
          <div className="text-right">
            <div className="text-xs text-secondary-500">Progreso total</div>
            <div className="text-2xl font-bold text-secondary-900 dark:text-secondary-100">
              {proceso.progreso}%
            </div>
          </div>
          <div className="w-40 bg-secondary-200 rounded-full h-2.5 dark:bg-secondary-700">
            <div
              className="bg-primary-600 h-2.5 rounded-full transition-all duration-300"
              style={{ width: `${proceso.progreso}%` }}
            />
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => upsertMut.mutate()}
            disabled={upsertMut.isPending}
          >
            {upsertMut.isPending ? "Creando…" : "Iniciar proceso"}
          </Button>
        </div>
      </div>

      <div className="flex items-center gap-3 mb-4 text-xs">
        <span className="px-2 py-0.5 rounded bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400">
          Completados: {completados} de {PASOS_IMPORTACION.length}
        </span>
        {proceso.pasos_pendientes.length > 0 && (
          <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400">
            Pendientes: {proceso.pasos_pendientes.length}
          </span>
        )}
        {proceso.puede_completarse && (
          <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400">
            Puede marcarse como completado
          </span>
        )}
      </div>

      {/* Tarjeta "Te falta ahora" */}
      {pasoPendienteConfig && pendientesActuales.length > 0 && (
        <div
          ref={(el) => {
            if (el) stepRef.current[pasoPendienteConfig?.clave ?? ""] = el;
          }}
          id={`paso-${pasoPendienteConfig?.clave}`}
          className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40 mb-6"
        >
          <div className="flex flex-wrap justify-between items-start mb-3">
            <div>
              <h3 className="text-lg font-bold text-secondary-900 dark:text-secondary-100 mb-1">
                Te falta ahora
              </h3>
              <p className="text-sm text-secondary-500 dark:text-secondary-400">
                Comprueba estos puntos antes de continuar con{" "}
                <strong>{pasoPendienteConfig?.etiqueta ?? ""}</strong>.
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => irAPaso(pasoPendienteConfig?.clave ?? "")}
            >
              Seguir con este paso
            </Button>
          </div>
          <ul className="list-disc pl-5 space-y-1 text-sm text-secondary-700 dark:text-secondary-300">
            {pendientesActuales.slice(0, 6).map((cb) => (
              <li key={cb.id}>{cb.texto}</li>
            ))}
            {pendientesActuales.length > 6 && (
              <li className="text-xs text-secondary-500">
                Y {pendientesActuales.length - 6} más…
              </li>
            )}
          </ul>
        </div>
      )}

      {/* Tarjeta "Lo que te cuesta" */}
      <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40 mb-6">
        <div className="flex justify-between items-baseline mb-3">
          <h3 className="text-lg font-bold text-secondary-900 dark:text-secondary-100">
            Lo que te cuesta
          </h3>
          <span className="text-xs font-medium text-secondary-400">
            Gastos fijos estimados (perfil España)
          </span>
        </div>
        <table className="w-full text-sm text-secondary-700 dark:text-secondary-300">
          <tbody>
            <tr className="border-b border-secondary-100 dark:border-secondary-700/40">
              <td className="py-2">
                Transporte puerta a puerta DE → ES
              </td>
              <td className="py-2 text-right font-medium">1.200 €</td>
            </tr>
            <tr className="border-b border-secondary-100 dark:border-secondary-700/40">
              <td className="py-2">Matriculación + tasas DGT</td>
              <td className="py-2 text-right font-medium">450 €</td>
            </tr>
            <tr className="border-b border-secondary-100 dark:border-secondary-700/40">
              <td className="py-2">ITV de importación</td>
              <td className="py-2 text-right font-medium">90 €</td>
            </tr>
            <tr className="border-b border-secondary-100 dark:border-secondary-700/40">
              <td className="py-2">Gestoría + transferencia</td>
              <td className="py-2 text-right font-medium">280 €</td>
            </tr>
            <tr className="border-b border-secondary-100 dark:border-secondary-700/40">
              <td className="py-2">Otros (seguro tránsito, imprevistos)</td>
              <td className="py-2 text-right font-medium">200 €</td>
            </tr>
            <tr className="border-t border-secondary-200 pt-2">
              <td className="py-2 text-secondary-500">
                Total gastos fijos
              </td>
              <td className="py-2 text-right font-bold text-secondary-900 dark:text-secondary-100">
                {GASTOS_FIJOS_ESTIMADOS.toLocaleString("es-ES")} €
              </td>
            </tr>
          </tbody>
        </table>
        <p className="mt-3 text-xs text-secondary-500 dark:text-secondary-400">
          A estos gastos fijos se suman los impuestos y comisiones variables
          (sobre el precio de compra) y el propio precio del coche. Usa la{" "}
          <Link
            href="/import-calculator"
            className="text-primary-600 underline hover:text-primary-400 dark:text-primary-400"
          >
            calculadora de importación
          </Link>{" "}
          para obtener el total exacto con tu precio real.
        </p>
      </div>

      {pasosConConfig.map((config) => (
        <div
          ref={(el) => {
            if (el) stepRef.current[config.clave] = el;
          }}
          key={config.clave}
          id={`paso-${config.clave}`}
        >
          <PasoCard
            key={config.clave}
            paso={config}
            proceso={proceso}
            candidateId={candidateId}
            queryClient={queryClient}
            highlight={stepToHighlight === config.clave}
          />
        </div>
      ))}
    </div>
  );
}
