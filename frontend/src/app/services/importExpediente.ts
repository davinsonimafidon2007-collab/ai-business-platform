import { api } from "@/app/services/api/client";

export type DocumentoInfo = {
  clave: string;
  etiqueta: string;
  estado: "pendiente" | "completado" | "no_aplica";
  fecha: string | null;
  notas: string | null;
};

export type ImportExpediente = {
  id: string;
  candidate_id: string;
  status: "borrador" | "en_curso" | "completado";
  status_label: string;
  progreso: number;
  documentos: DocumentoInfo[];
  documentos_pendientes: string[];
  puede_completarse: boolean;
  fecha_limite: string | null;
  notas_globales: string | null;
  created_at: string | null;
  updated_at: string | null;
};

export type ExpedienteUpdate = {
  status?: "borrador" | "en_curso" | "completado" | null;
  fecha_limite?: string | null;
  notas_globales?: string | null;
};

export type DocumentoUpdate = {
  estado: "pendiente" | "completado" | "no_aplica";
  fecha?: string | null;
  notas?: string | null;
};

export type ProgresoExpediente = {
  candidate_id: string;
  progreso: number;
  documentos_pendientes: string[];
  puede_completarse: boolean;
  status: string;
  documentos_total: number;
};

export async function getExpediente(
  candidateId: string
): Promise<ImportExpediente> {
  const { data } = await api.get<ImportExpediente>(
    `/import-expediente/${candidateId}`
  );
  return data;
}

export async function upsertExpediente(
  candidateId: string,
  body: ExpedienteUpdate
): Promise<ImportExpediente> {
  const { data } = await api.post<ImportExpediente>(
    `/import-expediente/${candidateId}`,
    body
  );
  return data;
}

export async function updateDocumento(
  candidateId: string,
  clave: string,
  body: DocumentoUpdate
): Promise<ImportExpediente> {
  const { data } = await api.patch<ImportExpediente>(
    `/import-expediente/${candidateId}/documentos/${clave}`,
    body
  );
  return data;
}

export async function getProgresoExpediente(
  candidateId: string
): Promise<ProgresoExpediente> {
  const { data } = await api.get<ProgresoExpediente>(
    `/import-expediente/${candidateId}/progreso`
  );
  return data;
}
