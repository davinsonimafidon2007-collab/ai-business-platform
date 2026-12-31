"use client";

import { useState, useEffect, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import {
  createCandidate,
  getCandidate,
  extractCandidateText,
  analyzeCandidate,
  getGlobalRanking,
  createSession,
  eur,
  pct,
} from "@/app/services/manualCandidates";
import {
  getExpediente,
  upsertExpediente,
  updateDocumento,
  type DocumentoUpdate,
  type ExpedienteUpdate,
  type ImportExpediente,
} from "@/app/services/importExpediente";
import { Button } from "@/app/components/ui/button";
import ImportProcessSteps from "@/app/features/import-proceso/ImportProcessSteps";

const FIELDS = [
  { key: "brand", label: "Marca" },
  { key: "model", label: "Modelo" },
  { key: "version", label: "Versión" },
  { key: "year", label: "Año" },
  { key: "mileage", label: "Kilómetros" },
  { key: "price", label: "Precio (EUR)" },
  { key: "fuel", label: "Combustible" },
  { key: "transmission", label: "Transmisión" },
  { key: "seller_type", label: "Vendedor" },
  { key: "location", label: "Ubicación" },
];

export default function ManualCandidatesPage() {
  const [sessionId, setSessionId] = useState<string>("");
  const [candidateId, setCandidateId] = useState<string>("");
  const [pasteText, setPasteText] = useState<string>("");
  const [extractedFields, setExtractedFields] = useState<
    Record<string, any> | null
  >(null);
  const [extractionStatus, setExtractionStatus] = useState<string | null>(null);

  const queryClient = useQueryClient();

  const { data: ranking, isLoading: rankingLoading } = useQuery({
    queryKey: ["manual-candidates-ranking"],
    queryFn: getGlobalRanking,
    retry: 1,
  });

  const createSessionMut = useMutation({
    mutationFn: createSession,
    onSuccess: (data) => {
      setSessionId(data.session_id);
    },
  });

  const createCandidateMut = useMutation({
    mutationFn: createCandidate,
    onSuccess: (data) => {
      setCandidateId(data.id);
      setExtractedFields(null);
      setExtractionStatus(null);
      setPasteText("");
      queryClient.invalidateQueries({ queryKey: ["manual-candidates-ranking"] });
    },
  });

  const extractTextMut = useMutation({
    mutationFn: () =>
      extractCandidateText(candidateId, { text: pasteText }),
    onSuccess: (data) => {
      setExtractedFields(data.candidate.extracted);
      setExtractionStatus(data.status);
      queryClient.invalidateQueries({ queryKey: ["manual-candidates-ranking"] });
    },
  });

  const analyzeMut = useMutation({
    mutationFn: () => analyzeCandidate(candidateId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["manual-candidates-ranking"] });
    },
  });

  const [expediente, setExpediente] = useState<ImportExpediente | null>(null);

  const upsertExpedienteMut = useMutation({
    mutationFn: (body?: ExpedienteUpdate) =>
      upsertExpediente(candidateId, body ?? {}),
    onSuccess: (data) => setExpediente(data),
  });

  const updateDocumentoMut = useMutation({
    mutationFn: ({ clave, body }: { clave: string; body: DocumentoUpdate }) =>
      updateDocumento(candidateId, clave, body),
    onSuccess: (data) => setExpediente(data),
  });

  // Carga el expediente del candidato (o lo crea en borrador si aún no existe)
  useEffect(() => {
    if (!candidateId) return;
    let mounted = true;
    getExpediente(candidateId)
      .then((data) => {
        if (mounted) setExpediente(data);
      })
      .catch((err: any) => {
        if (mounted && err?.response?.status === 404) {
          upsertExpedienteMut.mutate(undefined);
        }
      });
    return () => {
      mounted = false;
    };
  }, [candidateId, upsertExpedienteMut]);

  const ensureSession = useCallback(() => {
    if (!sessionId) {
      createSessionMut.mutate(undefined);
    }
  }, [sessionId, createSessionMut]);

  useEffect(() => {
    if (!sessionId) {
      ensureSession();
    }
  }, [sessionId, ensureSession]);

  const handleCreateCandidate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!sessionId) return;
    createCandidateMut.mutate({
      session_id: sessionId,
      source: "web",
    });
  };

  const handlePasteExtract = (e: React.FormEvent) => {
    e.preventDefault();
    if (!candidateId || !pasteText.trim()) return;
    extractTextMut.mutate();
  };

  const handleAnalyze = () => {
    if (!candidateId) return;
    analyzeMut.mutate();
  };

  const fieldValue = (key: string) => {
    if (!extractedFields) return null;
    const f = extractedFields[key];
    return f?.value ?? null;
  };

  const fieldStatus = (key: string) => {
    if (!extractedFields) return "unavailable";
    return extractedFields[key]?.status ?? "unavailable";
  };

  const candidateItem = ranking?.results?.find(
    (c: any) => c.id === candidateId
  );

  return (
    <div className="max-w-6xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
      <div className="flex flex-col lg:flex-row gap-6 mb-6">
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-secondary-900 dark:text-secondary-100 mb-2">
            Candidatos manuales
          </h1>
          <p className="text-secondary-500 dark:text-secondary-400 mb-4">
            Crea candidatos a partir de anuncios que hayas encontrado (pega el
            texto del anuncio) y analiza su rentabilidad de importación.
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => {
              createSessionMut.mutate(undefined);
            }}
            disabled={createSessionMut.isPending}
          >
            Nueva sesión
          </Button>
        </div>
      </div>

      {/* Paso 1: Crear candidato */}
      <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40 mb-6">
        <h2 className="text-lg font-bold text-secondary-900 dark:text-secondary-100 mb-3">
          1. Crear candidato
        </h2>
        <form onSubmit={handleCreateCandidate} className="flex flex-wrap gap-3 items-end">
          <Button
            type="submit"
            variant="primary"
            disabled={
              createCandidateMut.isPending || !sessionId || !!candidateId
            }
          >
            {createCandidateMut.isPending ? "Creando…" : "Crear candidato manual"}
          </Button>
          {sessionId && !candidateId && (
            <span className="text-xs text-green-600 dark:text-green-400">
              Sesión: {sessionId.slice(0, 8)}…
            </span>
          )}
          {candidateId && (
            <span className="text-xs text-green-600 dark:text-green-400">
              Candidato: {candidateId.slice(0, 8)}…
            </span>
          )}
        </form>
      </div>

      {!candidateId && (
        <div className="text-secondary-500 dark:text-secondary-400 text-sm mb-6">
          Crea un candidato para empezar a pegar el texto de un anuncio.
        </div>
      )}

      {candidateId && (
        <>
          {/* Paso 2: Pegar texto del anuncio */}
          <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40 mb-6">
            <h2 className="text-lg font-bold text-secondary-900 dark:text-secondary-100 mb-3">
              2. Pegar texto del anuncio
            </h2>
            <p className="text-secondary-500 dark:text-secondary-400 text-sm mb-3">
              Copia la descripción de un anuncio (mobile.de, AutoScout24, etc.)
              y pégala aquí. El sistema extraerá marca, modelo, precio, año,
              kilómetros y más campos automáticamente.
            </p>
            <form onSubmit={handlePasteExtract} className="flex flex-col gap-3">
              <textarea
                id="paste-text"
                rows={6}
                value={pasteText}
                onChange={(e) => setPasteText(e.target.value)}
                placeholder="Pega aquí el texto del anuncio de coche…"
                className="w-full rounded-md border border-secondary-300 bg-white px-3 py-1.5 text-sm text-secondary-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
              />
              <Button
                type="submit"
                variant="primary"
                disabled={
                  extractTextMut.isPending ||
                  !pasteText.trim() ||
                  extractTextMut.isPending
                }
              >
                {extractTextMut.isPending ? "Extrayendo…" : "Extraer campos del texto"}
              </Button>
              {extractTextMut.isError && (
                <p className="text-sm text-red-600 dark:text-red-400">
                  Error al extraer campos del texto.
                </p>
              )}
            </form>
          </div>

          {/* Paso 3: Campos extraídos */}
          {extractedFields && (
            <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40 mb-6">
              <div className="flex justify-between items-start mb-3">
                <div>
                  <h2 className="text-lg font-bold text-secondary-900 dark:text-secondary-100">
                    3. Campos extraídos
                  </h2>
                  <p className="text-secondary-500 dark:text-secondary-400 text-sm">
                    Estado:{" "}
                    <span
                      className={`font-medium ${
                        extractionStatus === "EXTRACTED"
                          ? "text-green-600 dark:text-green-400"
                          : "text-amber-600 dark:text-amber-400"
                      }`}
                    >
                      {extractionStatus}
                    </span>
                  </p>
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {FIELDS.map((field) => {
                  const value = fieldValue(field.key);
                  const status = fieldStatus(field.key);
                  return (
                    <div
                      key={field.key}
                      className="rounded-md border p-3 bg-white dark:bg-secondary-900/40 border-secondary-200 dark:border-secondary-700"
                    >
                      <div className="flex justify-between items-start mb-1">
                        <span className="text-xs font-medium text-secondary-600 dark:text-secondary-300">
                          {field.label}
                        </span>
                        <span
                          className={`text-[10px] font-bold rounded-full px-1.5 py-0.5 ${
                            status === "extracted"
                              ? "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400"
                              : "bg-secondary-100 text-secondary-500 dark:bg-secondary-800 dark:text-secondary-400"
                          }`}
                        >
                          {status}
                        </span>
                      </div>
                      <div className="text-sm text-secondary-900 dark:text-secondary-100 font-medium">
                        {value == null ? "—" : value}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Paso 4: Analizar rentabilidad */}
          {extractedFields && (
            <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40 mb-6">
              <h2 className="text-lg font-bold text-secondary-900 dark:text-secondary-100 mb-3">
                4. Analizar rentabilidad
              </h2>
              <p className="text-secondary-500 dark:text-secondary-400 text-sm mb-3">
                Pasa el candidato por el motor económico para calcular el coste
                total de importación, el beneficio neto y el ROI.
              </p>
              <Button
                variant="primary"
                onClick={handleAnalyze}
                disabled={analyzeMut.isPending || !fieldValue("price")}
              >
                {analyzeMut.isPending ? "Analizando…" : "Calcular rentabilidad"}
              </Button>
              {!fieldValue("price") && (
                <p className="mt-2 text-xs text-amber-600 dark:text-amber-400">
                  Se necesita el precio del anuncio para calcular la rentabilidad.
                </p>
              )}
            </div>
          )}

          {/* Paso 5: Ranking global */}
          <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40">
            <h2 className="text-lg font-bold text-secondary-900 dark:text-secondary-100 mb-3">
              5. Ranking global (manual vs automático)
            </h2>
            {rankingLoading ? (
              <p className="text-secondary-500 dark:text-secondary-400">Cargando…</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="bg-secondary-100 dark:bg-secondary-800/40">
                      <th className="px-3 py-2 text-xs font-medium text-secondary-600 dark:text-secondary-300">
                        Origen
                      </th>
                      <th className="px-3 py-2 text-xs font-medium text-secondary-600 dark:text-secondary-300">
                        Marca / Modelo
                      </th>
                      <th className="px-3 py-2 text-xs font-medium text-secondary-600 dark:text-secondary-300 text-right">
                        Precio
                      </th>
                      <th className="px-3 py-2 text-xs font-medium text-secondary-600 dark:text-secondary-300 text-right">
                        Beneficio neto
                      </th>
                      <th className="px-3 py-2 text-xs font-medium text-secondary-600 dark:text-secondary-300 text-right">
                        ROI
                      </th>
                      <th className="px-3 py-2 text-xs font-medium text-secondary-600 dark:text-secondary-300 text-center">
                        Estado
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {(ranking?.results ?? []).map((c: any) => (
                      <tr
                        key={c.id}
                        className="border-b border-secondary-200 dark:border-secondary-700/40"
                      >
                        <td className="px-3 py-2 text-secondary-600 dark:text-secondary-300">
                          {c.origin === "manual" ? "Manual" : "Automático"}
                        </td>
                        <td className="px-3 py-2 text-secondary-900 dark:text-secondary-100">
                          {c.brand} {c.model}
                        </td>
                        <td className="px-3 py-2 text-right text-secondary-900 dark:text-secondary-100">
                          {eur(c.price)}
                        </td>
                        <td className="px-3 py-2 text-right">
                          {c.net_profit != null ? (
                            <span
                              className={"font-medium " + ((c.net_profit as number) >= 0 ? "text-green-600 dark:text-green-400" : "text-red-600 dark:text-red-400")}
                            >
                              {eur(c.net_profit)}
                            </span>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="px-3 py-2 text-right text-secondary-900 dark:text-secondary-100">
                          {pct(c.roi)}
                        </td>
                        <td className="px-3 py-2 text-center text-xs">
                          <span
                            className={"rounded-full px-2 py-0.5 " + (c.extraction_status === "ANALYZED" ? "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400" : c.extraction_status === "EXTRACTED" ? "bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400" : "bg-secondary-100 text-secondary-500 dark:bg-secondary-800 dark:text-secondary-400")}
                          >
                            {c.extraction_status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              {(ranking?.total ? <p className="mt-2 text-xs text-secondary-500 dark:text-secondary-400">{ranking.total} candidato(s) en el ranking</p> : null)}
              </div>
            )}
          </div>

          {/* Paso 6: Expediente de importación */}
          <div className="rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40">
            <h2 className="text-lg font-bold text-secondary-900 dark:text-secondary-100 mb-3">
              6. Expediente de importación
            </h2>
            <p className="text-secondary-500 dark:text-secondary-400 text-sm mb-4">
              Checklist de documentos para importar el vehículo: Teil I/II y COC
              en Alemania, factura e IEDMT (modelo 576), ITV de importación y
              matrícula en la DGT en España.
            </p>
            {expediente ? (
              <>
                <div className="flex flex-wrap justify-between items-center mb-4 gap-4">
                  <div>
                    <span
                      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
                        expediente.status === "completado"
                          ? "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400"
                          : expediente.status === "en_curso"
                          ? "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400"
                          : "bg-secondary-100 text-secondary-500 dark:bg-secondary-800 dark:text-secondary-400"
                      }`}
                    >
                      {expediente.status_label}
                    </span>
                  </div>
                  <div className="text-right hidden sm:block">
                    <div className="text-xs text-secondary-500">Progreso</div>
                    <div className="text-lg font-bold text-secondary-900 dark:text-secondary-100">
                      {expediente.progreso}%
                    </div>
                  </div>
                </div>
                <div className="w-full bg-secondary-200 rounded-full h-2 dark:bg-secondary-700 mb-2">
                  <div
                    className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                    style={{ width: `${expediente.progreso}%` }}
                  />
                </div>
                <p className="text-xs text-secondary-500 mb-4">
                  {expediente.documentos_pendientes.length} documento(s)
                  pendiente(s){expediente.puede_completarse
                    ? " — puede marcarse el expediente como completado"
                    : ""}
                </p>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm border-collapse">
                    <thead>
                      <tr className="bg-secondary-100 dark:bg-secondary-800/40">
                        <th className="px-3 py-2 text-left text-xs font-medium text-secondary-600 dark:text-secondary-300">
                          Documento
                        </th>
                        <th className="px-3 py-2 text-left text-xs font-medium text-secondary-600 dark:text-secondary-300 w-48">
                          Estado
                        </th>
                        <th className="px-3 py-2 text-left text-xs font-medium text-secondary-600 dark:text-secondary-300 w-44">
                          Fecha
                        </th>
                        <th className="px-3 py-2 text-left text-xs font-medium text-secondary-600 dark:text-secondary-300">
                          Notas
                        </th>
                        <th className="px-3 py-2 text-right text-xs font-medium text-secondary-600 dark:text-secondary-300 w-24">
                          Guardar
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {expediente.documentos.map((doc) => (
                        <tr
                          key={doc.clave}
                          className="border-b border-secondary-100 dark:border-secondary-700/40"
                        >
                          <td className="px-3 py-2 text-secondary-900 dark:text-secondary-100">
                            {doc.etiqueta}
                          </td>
                          <td className="px-3 py-2">
                            <select
                              value={doc.estado}
                              onChange={(e) =>
                                updateDocumentoMut.mutate({
                                  clave: doc.clave,
                                  body: {
                                    estado: e.target.value as DocumentoUpdate["estado"],
                                  },
                                })
                              }
                              disabled={updateDocumentoMut.isPending}
                              className="rounded-md border border-secondary-300 bg-white px-2 py-1.5 text-sm dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
                            >
                              <option value="pendiente">Pendiente</option>
                              <option value="completado">Completado</option>
                              <option value="no_aplica">No aplica</option>
                            </select>
                          </td>
                          <td className="px-3 py-2">
                            <input
                              type="date"
                              value={doc.fecha ?? ""}
                              onChange={(e) =>
                                updateDocumentoMut.mutate({
                                  clave: doc.clave,
                                  body: {
                                    estado: doc.estado,
                                    fecha: e.target.value || null,
                                  },
                                })
                              }
                              disabled={updateDocumentoMut.isPending}
                              className="rounded-md border border-secondary-300 bg-white px-2 py-1.5 text-sm dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
                            />
                          </td>
                          <td className="px-3 py-2">
                            <input
                              type="text"
                              value={doc.notas ?? ""}
                              onChange={(e) =>
                                updateDocumentoMut.mutate({
                                  clave: doc.clave,
                                  body: {
                                    estado: doc.estado,
                                    notas: e.target.value || null,
                                  },
                                })
                              }
                              placeholder="Notas…"
                              disabled={updateDocumentoMut.isPending}
                              className="rounded-md border border-secondary-300 bg-white px-2 py-1.5 text-sm dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
                            />
                          </td>
                          <td className="px-3 py-2 text-right">
                            {updateDocumentoMut.isPending ? (
                              <span className="text-xs text-primary-600 dark:text-primary-400">
                                Guardando…
                              </span>
                            ) : (
                              <span className="text-xs text-secondary-400">
                                Guardado al instante
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {expediente.puede_completarse && (
                  <div className="mt-3 flex items-center gap-2">
                    <Button
                      variant="outline"
                      onClick={() =>
                        upsertExpedienteMut.mutate({
                          status: "completado",
                        })
                      }
                      disabled={upsertExpedienteMut.isPending}
                    >
                      Marcar expediente como completado
                    </Button>
                    <span className="text-xs text-secondary-500 dark:text-secondary-400">
                      Todos los documentos están resueltos.
                    </span>
                  </div>
                )}
              </>
            ) : (
              <p className="text-secondary-500 dark:text-secondary-400 text-sm">
                Cargando expediente…
              </p>
            )}
          </div>

          {/* Paso 7: Proceso de importación (9 pasos de verificación) */}
          <ImportProcessSteps candidateId={candidateId} />
        </>
      )}
    </div>
  );
}
