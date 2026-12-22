import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Search, UserMinus, UserPlus } from "lucide-react";
import { doctorsApi, DoctorRead, setDoctorSchedulingCategory } from "../../api/doctors";
import { ConfirmDialog } from "../../components/ConfirmDialog";

export function EmergencyRoster() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [showAddPanel, setShowAddPanel] = useState(false);
  const [selectedToRemove, setSelectedToRemove] = useState<DoctorRead | null>(null);
  const [feedback, setFeedback] = useState("");
  const { data: doctors, isLoading } = useQuery({ queryKey: ["doctors", "all"], queryFn: () => doctorsApi.list("all") });
  const { data: ranks = [] } = useQuery({ queryKey: ["doctor-ranks"], queryFn: doctorsApi.listRanks });
  const { data: departments = [] } = useQuery({ queryKey: ["doctor-departments"], queryFn: doctorsApi.listDepartments });
  const roster = (doctors?.items ?? []).filter(doctor => doctor.scheduling_category === "emergency_informational");
  const candidates = useMemo(() => {
    const normalized = search.trim().toLocaleLowerCase("es");
    return (doctors?.items ?? []).filter(doctor =>
      doctor.scheduling_category === "calendar" && (!normalized || doctor.name.toLocaleLowerCase("es").includes(normalized))
    );
  }, [doctors?.items, search]);
  const rankName = (doctor: DoctorRead) => ranks.find(rank => rank.id === doctor.rank_id)?.name ?? "Sin rango";
  const departmentName = (doctor: DoctorRead) => departments.find(department => department.id === doctor.department_id)?.name ?? "Sin departamento";
  const changeCategory = useMutation({
    mutationFn: ({ id, category }: { id: string; category: DoctorRead["scheduling_category"] }) => setDoctorSchedulingCategory(id, category),
    onSuccess: (_result, variables) => {
      setFeedback(variables.category === "emergency_informational" ? "Médico agregado al padrón de Emergencia." : "Médico retirado del padrón y habilitado para planificación de calendario.");
      setSearch("");
      setShowAddPanel(false);
      setSelectedToRemove(null);
      queryClient.invalidateQueries({ queryKey: ["doctors"] });
      queryClient.invalidateQueries({ queryKey: ["doctor-ranks"] });
      queryClient.invalidateQueries({ queryKey: ["doctor-departments"] });
    },
    onError: () => setFeedback("No se pudo actualizar el padrón. Intenta de nuevo."),
  });

  return (
    <section className="emergency-roster" aria-labelledby="emergency-roster-heading">
      <header className="emergency-roster-header">
        <div>
          <p className="emergency-roster-eyebrow">PADRÓN INFORMATIVO</p>
          <h3 id="emergency-roster-heading">Médicos de Emergencia</h3>
          <p>Estos médicos quedan fuera de la selección de Pista y Disponible en los calendarios.</p>
        </div>
        <span className="emergency-roster-count">{roster.length} {roster.length === 1 ? "médico" : "médicos"}</span>
      </header>

      <div className="emergency-roster-add">
        {!showAddPanel ? (
          <button type="button" className="btn-primary emergency-add-trigger" onClick={() => setShowAddPanel(true)}>
            <UserPlus size={16} aria-hidden="true" /> Agregar médico
          </button>
        ) : <>
        <div className="emergency-add-panel-heading">
          <label htmlFor="emergency-doctor-search">Agregar médico existente</label>
          <button type="button" className="btn-ghost emergency-add-cancel" onClick={() => { setShowAddPanel(false); setSearch(""); }}>Cancelar</button>
        </div>
        <div className="emergency-search-wrap">
          <Search size={17} aria-hidden="true" />
          <input id="emergency-doctor-search" aria-label="Buscar médico para emergencia" role="combobox" aria-expanded={showAddPanel && candidates.length > 0} aria-controls="emergency-doctor-options" aria-autocomplete="list" value={search} onChange={event => setSearch(event.target.value)} placeholder="Buscar por nombre…" />
        </div>
        {showAddPanel && candidates.length > 0 && <ul id="emergency-doctor-options" className="emergency-doctor-options" role="listbox">
          {candidates.map(doctor => <li key={doctor.id} role="option" aria-selected={false}>
            <button type="button" onClick={() => changeCategory.mutate({ id: doctor.id, category: "emergency_informational" })} disabled={changeCategory.isPending}>
              <span><strong>{doctor.name}</strong><small>{rankName(doctor)} · {departmentName(doctor)}</small></span><UserPlus size={17} aria-hidden="true" />
            </button>
          </li>)}
        </ul>}
        {showAddPanel && candidates.length === 0 && <p className="emergency-search-empty">{search.trim() ? "No hay médicos disponibles que coincidan con esa búsqueda." : "No hay médicos disponibles para agregar."}</p>}
        </>}
      </div>

      {feedback && <p className="emergency-feedback" role="status">{feedback}</p>}
      {isLoading ? <p>Cargando padrón…</p> : roster.length === 0 ? <div className="emergency-roster-empty"><strong>El padrón está vacío.</strong><span>Busca un médico arriba para agregarlo a Emergencia.</span></div> : (
        <div className="emergency-table-wrap"><table className="emergency-table">
          <thead><tr><th>Médico</th><th>Rango</th><th>Departamento</th><th>Estado de servicio</th><th><span className="sr-only">Acciones</span></th></tr></thead>
          <tbody>{roster.map(doctor => <tr key={doctor.id}>
            <td data-label="Médico"><strong>{doctor.name}</strong></td>
            <td data-label="Rango">{rankName(doctor)}</td>
            <td data-label="Departamento">{departmentName(doctor)}</td>
            <td data-label="Estado de servicio"><span className={doctor.service_active ? "emergency-status is-active" : "emergency-status"}>{doctor.service_active ? "Activo" : "Inactivo"}</span></td>
            <td className="emergency-action-cell"><button type="button" className="btn-ghost btn-danger emergency-remove" aria-label={`Retirar ${doctor.name} del padrón`} onClick={() => setSelectedToRemove(doctor)}><UserMinus size={15} /> Retirar</button></td>
          </tr>)}</tbody>
        </table></div>
      )}

      <ConfirmDialog open={Boolean(selectedToRemove)} title="Retirar del padrón de Emergencia" message={`¿Retirar a ${selectedToRemove?.name ?? "este médico"}?`} detail="El médico volverá a estar disponible para que el encargado lo asigne a Pista o Disponible. Sus áreas no se asignan automáticamente." confirmLabel="Retirar del padrón" cancelLabel="Cancelar" warning="Esta acción cambia su elegibilidad para calendarios futuros." onConfirm={() => selectedToRemove && changeCategory.mutate({ id: selectedToRemove.id, category: "calendar" })} onCancel={() => setSelectedToRemove(null)} isLoading={changeCategory.isPending} loadingLabel="Actualizando…" />
    </section>
  );
}
