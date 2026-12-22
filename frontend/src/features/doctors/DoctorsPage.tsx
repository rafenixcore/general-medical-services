import { useState } from "react";
import { DoctorList } from "./DoctorList";
import { DoctorForm } from "./DoctorForm";
import { DoctorsByDay } from "./DoctorsByDay";
import { DoctorsByArea } from "./DoctorsByArea";
import { DoctorsByDepartment } from "./DoctorsByDepartment";
import { DoctorsCoverage } from "./DoctorsCoverage";
import { DoctorRead } from "../../api/doctors";
import { useAuth } from "../../context/AuthContext";
import { EmergencyRoster } from "./EmergencyRoster";

type Tab = "list" | "emergency" | "by-day" | "by-area" | "coverage" | "by-department";

export function DoctorsPage() {
  const [editingDoctor, setEditingDoctor] = useState<DoctorRead | undefined>();
  const [showForm, setShowForm] = useState(false);
  const [tab, setTab] = useState<Tab>("list");
  const { currentUser } = useAuth();
  const isEncargadoPlus = currentUser && (currentUser.role === "encargado" || currentUser.role === "admin");

  return (
    <>
      <div className="feature-panel">
        <div className="feature-header">
          <h2>Médicos</h2>
        </div>

        <div className="doctors-tabs" role="tablist" aria-label="Secciones de médicos">
          <button
            role="tab" aria-selected={tab === "list"} className={tab === "list" ? "doctors-tab is-active" : "doctors-tab"}
            onClick={() => setTab("list")}
          >
            Lista
          </button>
          {isEncargadoPlus && (
            <button role="tab" aria-selected={tab === "emergency"} className={tab === "emergency" ? "doctors-tab is-active" : "doctors-tab"} onClick={() => setTab("emergency")}>
              Emergencia
            </button>
          )}
          {isEncargadoPlus && (
            <button
              role="tab" aria-selected={tab === "by-day"} className={tab === "by-day" ? "doctors-tab is-active" : "doctors-tab"}
              onClick={() => setTab("by-day")}
            >
              Por Día
            </button>
          )}
          {isEncargadoPlus && (
            <button
              role="tab" aria-selected={tab === "by-area"} className={tab === "by-area" ? "doctors-tab is-active" : "doctors-tab"}
              onClick={() => setTab("by-area")}
            >
              Por Área
            </button>
          )}
          {isEncargadoPlus && (
            <button
              role="tab" aria-selected={tab === "coverage"} className={tab === "coverage" ? "doctors-tab is-active" : "doctors-tab"}
              onClick={() => setTab("coverage")}
            >
              Cobertura
            </button>
          )}
          {isEncargadoPlus && (
            <button
              role="tab" aria-selected={tab === "by-department"} className={tab === "by-department" ? "doctors-tab is-active" : "doctors-tab"}
              onClick={() => setTab("by-department")}
            >
              Por Departamento
            </button>
          )}
        </div>

        {tab === "list" ? (
          <>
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
        ) : tab === "emergency" ? (
          <EmergencyRoster />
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
