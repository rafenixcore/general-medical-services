import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DoctorsPage } from "./DoctorsPage";

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  setCategory: vi.fn(),
  currentUser: { role: "encargado", is_superadmin: false },
}));

vi.mock("../../context/AuthContext", () => ({ useAuth: () => ({ currentUser: mocks.currentUser }) }));
vi.mock("../../api/doctors", () => ({
  setDoctorSchedulingCategory: (...args: unknown[]) => mocks.setCategory(...args),
  doctorsApi: {
    list: (...args: unknown[]) => mocks.list(...args),
    listRanks: vi.fn().mockResolvedValue([{ id: "rank-1", name: "Teniente", abbreviation: "Tte.", active: true }]),
    listDepartments: vi.fn().mockResolvedValue([{ id: "dept-1", name: "Medicina", normalized_name: "medicina", active: true }]),
  },
}));
vi.mock("./DoctorList", () => ({ DoctorList: () => <div>Lista operativa</div> }));
vi.mock("./DoctorForm", () => ({ DoctorForm: () => null }));
vi.mock("./DoctorsByDay", () => ({ DoctorsByDay: () => null }));
vi.mock("./DoctorsByArea", () => ({ DoctorsByArea: () => null }));
vi.mock("./DoctorsByDepartment", () => ({ DoctorsByDepartment: () => null }));
vi.mock("./DoctorsCoverage", () => ({ DoctorsCoverage: () => null }));

const doctors = [
  { id: "em-1", name: "Dra. Emergencia", sex: "female", rank_id: "rank-1", department_id: "dept-1", active: true, service_active: true, participa_misiones: false, allowed_area_ids: ["pista"], scheduling_category: "emergency_informational" },
  { id: "cal-1", name: "Dr. Calendario", sex: "male", rank_id: "rank-1", department_id: "dept-1", active: true, service_active: true, participa_misiones: true, allowed_area_ids: ["disponible"], scheduling_category: "calendar" },
];

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}><DoctorsPage /></QueryClientProvider>);
}

describe("DoctorsPage emergency roster", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.currentUser.role = "encargado";
    mocks.currentUser.is_superadmin = false;
    mocks.list.mockResolvedValue({ items: doctors, total: doctors.length });
    mocks.setCategory.mockResolvedValue({});
  });

  it("shows Emergency as its own tab with full roster details and no fixed-nine warning", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("tab", { name: "Emergencia" }));

    expect(await screen.findByText("Dra. Emergencia")).toBeInTheDocument();
    expect(screen.getByText("Teniente")).toBeInTheDocument();
    expect(screen.getByText("Medicina")).toBeInTheDocument();
    expect(screen.queryByText(/faltan .* registros/i)).not.toBeInTheDocument();
    expect(screen.getByText("1 médico")).toBeInTheDocument();
  });

  it("shows a clear add action that opens the doctor search", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("tab", { name: "Emergencia" }));
    fireEvent.click(await screen.findByRole("button", { name: "Agregar médico" }));

    expect(await screen.findByRole("combobox", { name: /Buscar médico para emergencia/i })).toBeInTheDocument();
  });

  it("shows all available doctors in the dropdown before searching", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("tab", { name: "Emergencia" }));
    fireEvent.click(await screen.findByRole("button", { name: "Agregar médico" }));

    expect(await screen.findByRole("option", { name: /Dr\. Calendario/ })).toBeInTheDocument();
  });

  it("lets the encargado add an existing doctor through search", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("tab", { name: "Emergencia" }));
    fireEvent.click(await screen.findByRole("button", { name: "Agregar médico" }));
    fireEvent.change(await screen.findByRole("combobox", { name: /Buscar médico para emergencia/i }), {
      target: { value: "Calendario" },
    });
    fireEvent.click(await screen.findByRole("button", { name: /Dr\. Calendario/ }));

    await waitFor(() => expect(mocks.setCategory).toHaveBeenCalledWith("cal-1", "emergency_informational"));
  });

  it("requires confirmation before returning a doctor to calendar planning", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("tab", { name: "Emergencia" }));
    fireEvent.click(await screen.findByRole("button", { name: /Retirar Dra\. Emergencia del padrón/i }));
    fireEvent.click(screen.getByRole("button", { name: "Retirar del padrón" }));

    await waitFor(() => expect(mocks.setCategory).toHaveBeenCalledWith("em-1", "calendar"));
  });
});
