import { ClipboardList, Package, Factory, Users, Boxes, ArrowUpRight } from "lucide-react";

const modules = [
  { label: "Pedidos", description: "Pedidos recibidos y pendientes", icon: ClipboardList },
  { label: "Producción", description: "Órdenes y partes diarios", icon: Factory },
  { label: "Productos y variantes", description: "Catálogo, modelos y SKU", icon: Boxes },
  { label: "Inventario", description: "Materiales y productos terminados", icon: Package },
  { label: "Clientes y empleados", description: "Accesos y perfiles", icon: Users },
];

export default function App() {
  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand-mark">CT</div>
        <div className="brand-name">ControlTaller</div>
        <p className="brand-caption">GESTIÓN DE PRODUCCIÓN</p>
        <nav>
          <a className="nav-item active" href="#inicio">Resumen</a>
          {modules.map(({ label }) => <a className="nav-item" href="#" key={label}>{label}</a>)}
        </nav>
        <div className="sidebar-footer">Versión inicial · 0.1.0</div>
      </aside>
      <section className="content" id="inicio">
        <header className="topbar">
          <div><span className="eyebrow">PANEL DE CONTROL</span><h1>Resumen del taller</h1></div>
          <span className="user-chip">Administrador</span>
        </header>
        <section className="welcome">
          <div>
            <span className="eyebrow light">CONTROL DE OPERACIONES</span>
            <h2>Todo el taller,<br />en un solo lugar.</h2>
            <p>Pedidos, inventario y producción conectados en un flujo simple.</p>
          </div>
          <div className="welcome-icon"><Factory size={76} strokeWidth={1.2} /></div>
        </section>
        <div className="section-heading"><div><span className="eyebrow">MÓDULOS</span><h2>Gestión del taller</h2></div></div>
        <div className="module-grid">
          {modules.map(({ label, description, icon: Icon }) => (
            <article className="module-card" key={label}>
              <div className="module-icon"><Icon size={21} /></div>
              <div><h3>{label}</h3><p>{description}</p></div>
              <ArrowUpRight className="card-arrow" size={18} />
            </article>
          ))}
        </div>
        <p className="notice">Base visual de desarrollo. Los módulos se habilitarán a medida que se implementen las funciones y la conexión con la API.</p>
      </section>
    </main>
  );
}