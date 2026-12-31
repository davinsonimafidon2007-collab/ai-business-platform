import { api } from "@/app/services/api/client";

export type CheckboxItem = {
  id: string;
  texto: string;
  completado: boolean;
};

export type PreguntaAleman = {
  es: string;
  de: string;
};

export type PasoItem = {
  clave: string;
  etiqueta: string;
  estado: string;
  fecha: string | null;
  notas: string | null;
  checkboxes: CheckboxItem[];
  preguntas_aleman: PreguntaAleman[];
  alertas: string[];
};

export type PasoUpdate = {
  estado?: string | null;
  fecha?: string | null;
  notas?: string | null;
  checkboxes?: CheckboxItem[];
};

export type AyudaFaseUpdate = {
  necesita_ayuda: boolean;
};

export type ProcessUpdate = {
  status?: string | null;
  fecha_limite?: string | null;
  notas_globales?: string | null;
};

export type ImportProcess = {
  id: string;
  candidate_id: string;
  status: string;
  status_label: string;
  progreso: number;
  pasos: PasoItem[];
  pasos_pendientes: string[];
  puede_completarse: boolean;
  ayuda_por_fase: Record<string, boolean>;
  fecha_limite: string | null;
  notas_globales: string | null;
  created_at: string | null;
  updated_at: string | null;
};

export type ProgresoProceso = {
  candidate_id: string;
  progreso: number;
  pasos_pendientes: string[];
  puede_completarse: boolean;
  status: string;
  pasos_total: number;
};

export async function getProceso(
  candidateId: string
): Promise<ImportProcess> {
  const { data } = await api.get<ImportProcess>(
    `/import-proceso/${candidateId}`
  );
  return data;
}

export async function upsertProceso(
  candidateId: string,
  body: ProcessUpdate
): Promise<ImportProcess> {
  const { data } = await api.post<ImportProcess>(
    `/import-proceso/${candidateId}`,
    body
  );
  return data;
}

export async function updatePaso(
  candidateId: string,
  clave: string,
  body: PasoUpdate
): Promise<ImportProcess> {
  const { data } = await api.patch<ImportProcess>(
    `/import-proceso/${candidateId}/pasos/${clave}`,
    body
  );
  return data;
}

export async function updateAyudaFase(
  candidateId: string,
  clave: string,
  body: AyudaFaseUpdate
): Promise<ImportProcess> {
  const { data } = await api.patch<ImportProcess>(
    `/import-proceso/${candidateId}/ayuda/${clave}`,
    body
  );
  return data;
}

export async function getProgresoProceso(
  candidateId: string
): Promise<ProgresoProceso> {
  const { data } = await api.get<ProgresoProceso>(
    `/import-proceso/${candidateId}/progreso`
  );
  return data;
}
