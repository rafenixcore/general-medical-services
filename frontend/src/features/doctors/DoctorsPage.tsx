import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { doctorsApi } from "../../api/doctors";
import { DoctorList } from "./DoctorList";
import { DoctorForm } from "./DoctorForm";
import { DoctorsByDay } from "./DoctorsByDay";
import { DoctorsByArea } from "./DoctorsByArea";
import { DoctorsByDepartment } from "./DoctorsByDepartment";
import { DoctorsCoverage } from "./DoctorsCoverage";
import { DoctorRead } from "../../api/doctors";
import { useAuth } from "../../context/AuthContext";

type Tab = "list" | "by-day" | "by-area" | "coverage" | "by-department";

export function DoctorsPage() {
  const [editingDoctor, setEditingDoctor] = useState<DoctorRead | undefined>();
  const [showForm, setShowForm] = useState(false);
  const [tab, setTab] = useState<Tab>("list");
  const { currentUser } = useAuth();
  const { data: roster } = useQuery({ queryKey: ["doctors", "all"], queryFn: () => doctorsApi.list("all") });
  const informationalDoctors = (roster?.items ?? []).filter(d => d.scheduling_category === "emergency_informational");
  const isEncargadoPlus = currentUser && (currentUser.role === "encargado" || currentUser.role === "admin");

  return (
    <>
      <div className="feature-panel">
        <div className="feature-header">
          <h2>Médicos</h2>
        </div>

        <div style={{ display: "flex", gap: 4, borderBottom: "1px solid #e5e7eb", marginBottom: 20 }}>
          <button
            className={tab === "list" ? "btn-primary" : "btn-ghost"}
            style={{ padding: "8px 16px", borderRadius: "6px 6px 0 0", border: "none", fontSize: 13 }}
            onClick={() => setTab("list")}
          >
            Lista
          </button>
          {isEncargadoPlus && (
            <button
              className={tab === "by-day" ? "btn-primary" : "btn-ghost"}
              style={{ padding: "8px 16px", borderRadius: "6px 6px 0 0", border: "none", fontSize: 13 }}
              onClick={() => setTab("by-day")}
            >
              Por Día
            </button>
          )}
          {isEncargadoPlus && (
            <button
              className={tab === "by-area" ? "btn-primary" : "btn-ghost"}
              style={{ padding: "8px 16px", borderRadius: "6px 6px 0 0", border: "none", fontSize: 13 }}
              onClick={() => setTab("by-area")}
            >
              Por Área
            </button>
          )}
          {isEncargadoPlus && (
            <button
              className={tab === "coverage" ? "btn-primary" : "btn-ghost"}
              style={{ padding: "8px 16px", borderRadius: "6px 6px 0 0", border: "none", fontSize: 13 }}
              onClick={() => setTab("coverage")}
            >
              Cobertura
            </button>
          )}
          {isEncargadoPlus && (
            <button
              className={tab === "by-department" ? "btn-primary" : "btn-ghost"}
              style={{ padding: "8px 16px", borderRadius: "6px 6px 0 0", border: "none", fontSize: 13 }}
              onClick={() => setTab("by-department")}
            >
              Por Departamento
            </button>
          )}
        </div>

        {tab === "list" ? (
          <>
            <section aria-labelledby="emergency-informational-heading" style={{ marginBottom: 20 }}>
              <h3 id="emergency-informational-heading">Emergencia — informativo</h3>
              {informationalDoctors.length < 9 && <p role="status">Aviso: faltan {9 - informationalDoctors.length} registros del padrón conciliado.</p>}
              {informationalDoctors.length === 0 ? <p>No hay médicos informativos registrados.</p> : (
                <ul>{informationalDoctors.map(doctor => <li key={doctor.id}>{doctor.name}</li>)}</ul>
              )}
            </section>
            <DoctorList
              onAdd={() => { setEditingDoctor(undefined); setShowForm(true); }}
              onEdit={doc => { setEditingDoctor(doc); setShowForm(true); }}
            />
            {showForm && (
              <DoctorForm
                doctor={editingDoctor}
                onClose={() => { setShowForm(false); setEditingDoctor(undefined); }}
              />
            )}
          </>
        ) : tab === "by-day" ? (
          <DoctorsByDay />
        ) : tab === "by-area" ? (
          <DoctorsByArea />
        ) : tab === "coverage" ? (
          <DoctorsCoverage />
        ) : (
          <DoctorsByDepartment />
        )}
      </div>
    </>
  );
}
