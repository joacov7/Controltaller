import { FormEvent, useCallback, useEffect, useState } from "react";
import { Boxes, ClipboardList, Factory, LogOut, Package, RefreshCw, Users, LayoutDashboard, Plus, CheckCircle2 } from "lucide-react";

const API = (import.meta as any).env.VITE_API_URL || "http://localhost:8000";
type User = { id: number; full_name: string; email: string; role: string };
type Row = Record<string, any>;
type Page = "dashboard" | "orders" | "inventory" | "production" | "customers";

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem("ct_token") || "");
  const [user, setUser] = useState<User | null>(null);
  const [page, setPage] = useState<Page>("dashboard");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [rows, setRows] = useState<Row[]>([]);
  const [materials, setMaterials] = useState<Row[]>([]);
  const [orders, setOrders] = useState<Row[]>([]);
  const [production, setProduction] = useState<Row[]>([]);
  const [entries, setEntries] = useState<Row[]>([]);
  const [materialForm, setMaterialForm] = useState({ code: "", name: "", unit: "unidad" });
  const [movement, setMovement] = useState({ itemType: "MATERIAL", itemId: "", movement_type: "RECEIPT", quantity: "1", note: "" });
  const [prodForm, setProdForm] = useState({ code: "", variant_id: "", target_quantity: "1", note: "" });
  const [assignmentForm, setAssignmentForm] = useState({ production_order_item_id: "", employee_id: "", assigned_quantity: "1" });
  const [entryForm, setEntryForm] = useState({ assignment_id: "", production_date: new Date().toISOString().slice(0, 10), reported_quantity: "1", note: "" });

  const request = useCallback(async <T,>(path: string, options: RequestInit = {}): Promise<T> => {
    const response = await fetch(`${API}/api/v1${path}`, {
      ...options,
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers },
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "No se pudo completar la operación");
    return data as T;
  }, [token]);

  const load = useCallback(async () => {
    if (!token) return;
    try {
      const me = await request<User>("/auth/me");
      setUser(me);
      if (me.role === "ADMIN" || me.role === "SUPERVISOR") {
        const [b, m, o, p, e] = await Promise.all([
          request<Row[]>("/inventory/balances"), request<Row[]>("/inventory/materials"),
          request<Row[]>("/orders"), request<Row[]>("/production/orders"),
          request<Row[]>("/production/daily-entries"),
        ]);
        setRows(b); setMaterials(m); setOrders(o); setProduction(p); setEntries(e);
      }
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error de conexión");
      if ((e as Error).message.includes("Credenciales")) logout();
    }
  }, [token, request]);

  useEffect(() => { void load(); }, [load]);

  function logout() {
    localStorage.removeItem("ct_token"); setToken(""); setUser(null); setRows([]);
  }

  async function login(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError("");
    try {
      const result = await request<{ access_token: string; user: User }>("/auth/login", {
        method: "POST", body: JSON.stringify({ email, password }),
      });
      localStorage.setItem("ct_token", result.access_token); setToken(result.access_token); setUser(result.user);
    } catch (err) { setError(err instanceof Error ? err.message : "No se pudo iniciar sesión"); }
    finally { setBusy(false); }
  }

  async function action(fn: () => Promise<unknown>) {
    setBusy(true); setError("");
    try { await fn(); await load(); }
    catch (e) { setError(e instanceof Error ? e.message : "Error"); }
    finally { setBusy(false); }
  }

  if (!token || !user) return <main className="login-screen"><form className="login-card" onSubmit={login}>
    <div className="brand-mark">CT</div><span className="eyebrow">GESTIÓN DE PRODUCCIÓN</span>
    <h1>ControlTaller</h1><p>Ingresá con tu cuenta para administrar el taller.</p>
    <label>Email<input type="email" value={email} onChange={e => setEmail(e.target.value)} required /></label>
    <label>Contraseña<input type="password" value={password} onChange={e => setPassword(e.target.value)} required /></label>
    {error && <div className="error">{error}</div>}<button disabled={busy}>{busy ? "Ingresando..." : "Ingresar"}</button>
    <small>El acceso depende del usuario creado por el administrador.</small>
  </form></main>;

  const manager = user.role === "ADMIN" || user.role === "SUPERVISOR";
  const nav = [
    ["dashboard", "Resumen", LayoutDashboard], ["orders", "Pedidos", ClipboardList],
    ["inventory", "Inventario", Package], ["production", "Producción", Factory],
    ["customers", "Clientes", Users],
  ] as const;

  return <main className="shell">
    <aside className="sidebar"><div className="brand-mark">CT</div><div className="brand-name">ControlTaller</div>
      <p className="brand-caption">GESTIÓN DE PRODUCCIÓN</p><nav>{nav.map(([id, label, Icon]) =>
        <button key={id} className={page === id ? "nav-item active" : "nav-item"} onClick={() => setPage(id)}><Icon size={17}/>{label}</button>)}
      </nav><div className="sidebar-footer"><strong>{user.full_name}</strong><span>{user.role}</span><button className="logout" onClick={logout}><LogOut size={15}/> Cerrar sesión</button></div>
    </aside>
    <section className="content">
      <header className="topbar"><div><span className="eyebrow">PANEL DE CONTROL</span><h1>{nav.find(n => n[0] === page)?.[1]}</h1></div>
        <div className="header-actions"><span className="user-chip">{user.role}</span><button className="icon-button" onClick={() => void load()} title="Actualizar"><RefreshCw size={17}/></button></div>
      </header>
      {error && <div className="error banner">{error}</div>}
      {page === "dashboard" && <><section className="welcome"><div><span className="eyebrow light">CONTROL DE OPERACIONES</span><h2>Todo el taller,<br/>en un solo lugar.</h2><p>Pedidos, inventario y producción conectados.</p></div><Factory size={70}/></section>
        <div className="stats-grid"><Stat label="Pedidos" value={orders.length}/><Stat label="Materiales" value={materials.length}/><Stat label="Órdenes de producción" value={production.length}/><Stat label="Partes para revisar" value={entries.filter(x => x.status === "SUBMITTED").length}/></div>
        <p className="notice">Los movimientos de inventario y las aprobaciones de producción quedan registrados con usuario y fecha.</p></>}
      {page === "orders" && <><Section title="Pedidos recibidos" subtitle="Pedidos comerciales enviados por clientes."/><DataTable rows={orders} columns={[["Pedido","id"],["Cliente","customer_id"],["Estado","status"],["Total","total"],["Fecha","created_at"]]}/></>}
      {page === "inventory" && manager && <><Section title="Existencias" subtitle="Materias primas, insumos y productos terminados por variante."/>
        <div className="panel"><h3>Nuevo material</h3><form className="inline-form" onSubmit={e => {e.preventDefault(); void action(async()=>{await request("/inventory/materials",{method:"POST",body:JSON.stringify(materialForm)});setMaterialForm({code:"",name:"",unit:"unidad"});});}}>
          <input placeholder="Código" value={materialForm.code} onChange={e=>setMaterialForm({...materialForm,code:e.target.value})} required/><input placeholder="Nombre" value={materialForm.name} onChange={e=>setMaterialForm({...materialForm,name:e.target.value})} required/><input placeholder="Unidad" value={materialForm.unit} onChange={e=>setMaterialForm({...materialForm,unit:e.target.value})} required/><button disabled={busy}><Plus size={15}/> Crear</button></form></div>
        <div className="panel"><h3>Registrar movimiento</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void action(async()=>{const base=movement.itemType==="MATERIAL"?"/inventory/materials":"/inventory/variants";await request(`${base}/${movement.itemId}/movements`,{method:"POST",body:JSON.stringify({movement_type:movement.movement_type,quantity:movement.quantity,note:movement.note})});});}}>
          <select value={movement.itemType} onChange={e=>setMovement({...movement,itemType:e.target.value,itemId:""})}><option value="MATERIAL">Material</option><option value="VARIANT">Producto terminado</option></select>
          <select value={movement.itemId} onChange={e=>setMovement({...movement,itemId:e.target.value})} required><option value="">Seleccionar artículo</option>{(movement.itemType==="MATERIAL"?materials:[]).map(x=><option key={x.id} value={x.id}>{x.code} · {x.name}</option>)}{(movement.itemType==="VARIANT"?[]:[]).map(x=><option key={x.id} value={x.id}>{x.sku}</option>)}</select>
          <select value={movement.movement_type} onChange={e=>setMovement({...movement,movement_type:e.target.value})}><option value="RECEIPT">Entrada</option><option value="ISSUE">Salida</option></select><input type="number" min="0.001" step="0.001" value={movement.quantity} onChange={e=>setMovement({...movement,quantity:e.target.value})}/><input placeholder="Observación" value={movement.note} onChange={e=>setMovement({...movement,note:e.target.value})}/><button disabled={busy}><Plus size={15}/> Registrar</button></form>
          <small>Los ajustes de inventario se realizan desde la API con diferencia explícita. La salida no permite stock negativo.</small></div>
        <DataTable rows={rows} columns={[["Tipo","item_type"],["Código","code"],["Artículo","name"],["Unidad","unit"],["Stock","quantity"]]}/>
      </>}
      {page === "production" && <><Section title="Producción" subtitle="Órdenes, asignaciones y partes diarios. La aprobación acredita el producto terminado."/>
        {manager && <div className="panel"><h3>Crear orden de producción</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void action(async()=>{await request("/production/orders",{method:"POST",body:JSON.stringify({code:prodForm.code,note:prodForm.note,items:[{variant_id:Number(prodForm.variant_id),target_quantity:prodForm.target_quantity}]})});});}}>
          <input placeholder="Código de orden" value={prodForm.code} onChange={e=>setProdForm({...prodForm,code:e.target.value})} required/><input type="number" min="1" placeholder="ID variante" value={prodForm.variant_id} onChange={e=>setProdForm({...prodForm,variant_id:e.target.value})} required/><input type="number" min="0.001" step="0.001" value={prodForm.target_quantity} onChange={e=>setProdForm({...prodForm,target_quantity:e.target.value})}/><input placeholder="Observación" value={prodForm.note} onChange={e=>setProdForm({...prodForm,note:e.target.value})}/><button disabled={busy}>Crear orden</button></form></div>}
        {manager && <div className="panel"><h3>Asignar trabajo</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void action(async()=>{await request("/production/assignments",{method:"POST",body:JSON.stringify({production_order_item_id:Number(assignmentForm.production_order_item_id),employee_id:Number(assignmentForm.employee_id),assigned_quantity:assignmentForm.assigned_quantity})});});}}>
          <input type="number" placeholder="ID ítem orden" value={assignmentForm.production_order_item_id} onChange={e=>setAssignmentForm({...assignmentForm,production_order_item_id:e.target.value})} required/><input type="number" placeholder="ID empleado" value={assignmentForm.employee_id} onChange={e=>setAssignmentForm({...assignmentForm,employee_id:e.target.value})} required/><input type="number" step="0.001" min="0.001" value={assignmentForm.assigned_quantity} onChange={e=>setAssignmentForm({...assignmentForm,assigned_quantity:e.target.value})}/><button disabled={busy}>Asignar</button></form></div>}
        <div className="panel"><h3>Informar producción diaria</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void action(async()=>{await request("/production/daily-entries",{method:"POST",body:JSON.stringify({assignment_id:Number(entryForm.assignment_id),production_date:entryForm.production_date,reported_quantity:entryForm.reported_quantity,note:entryForm.note})});});}}>
          <input type="number" placeholder="ID asignación" value={entryForm.assignment_id} onChange={e=>setEntryForm({...entryForm,assignment_id:e.target.value})} required/><input type="date" value={entryForm.production_date} onChange={e=>setEntryForm({...entryForm,production_date:e.target.value})}/><input type="number" min="0.001" step="0.001" value={entryForm.reported_quantity} onChange={e=>setEntryForm({...entryForm,reported_quantity:e.target.value})}/><input placeholder="Observación" value={entryForm.note} onChange={e=>setEntryForm({...entryForm,note:e.target.value})}/><button disabled={busy}>Enviar parte</button></form></div>
        <Section title="Órdenes" subtitle="Seguimiento de órdenes creadas."/><DataTable rows={production} columns={[["Código","code"],["Estado","status"],["Creada por","created_by"],["Fecha","created_at"]]}/>
        <Section title="Partes diarios" subtitle="Pendientes de aprobación por supervisión."/><div className="table-wrap"><table><thead><tr><th>ID</th><th>Asignación</th><th>Fecha</th><th>Informado</th><th>Aprobado</th><th>Estado</th>{manager&&<th>Acción</th>}</tr></thead><tbody>{entries.map(x=><tr key={x.id}><td>#{x.id}</td><td>{x.assignment_id}</td><td>{x.production_date}</td><td>{x.reported_quantity}</td><td>{x.approved_quantity}</td><td><span className="status">{x.status}</span></td>{manager&&<td>{x.status==="SUBMITTED"&&<button className="small-button" onClick={()=>{const q=window.prompt("Unidades aprobadas",String(x.reported_quantity));if(q!==null)void action(()=>request(`/production/daily-entries/${x.id}/review`,{method:"POST",body:JSON.stringify({approved_quantity:q})}));}}><CheckCircle2 size={14}/> Revisar</button>}</td>}</tr>)}</tbody></table></div>
      </>}
      {page === "customers" && manager && <><Section title="Clientes" subtitle="Perfiles comerciales del portal."/><p className="notice">El alta y administración de usuarios de clientes está disponible mediante la API /api/v1/customers. En esta versión el panel muestra pedidos y actividad, pero todavía no incluye un formulario de alta de clientes.</p></>}
      {!manager && page !== "dashboard" && <div className="panel"><h3>Acceso restringido</h3><p>Este módulo requiere permisos de administración o supervisión.</p></div>}
    </section>
  </main>;
}

function Stat({label,value}:{label:string;value:number}) { return <article className="stat-card"><span>{label}</span><strong>{value}</strong></article>; }
function Section({title,subtitle}:{title:string;subtitle:string}) { return <div className="section-heading"><div><span className="eyebrow">CONTROLTALLER</span><h2>{title}</h2><p>{subtitle}</p></div></div>; }
function DataTable({rows,columns}:{rows:Row[];columns:[string,string][]}) { return <div className="table-wrap"><table><thead><tr>{columns.map(c=><th key={c[1]}>{c[0]}</th>)}</tr></thead><tbody>{rows.length===0?<tr><td colSpan={columns.length} className="empty">Todavía no hay registros.</td></tr>:rows.map((row,i)=><tr key={row.id??i}>{columns.map(c=><td key={c[1]}>{String(row[c[1]]??"—")}</td>)}</tr>)}</tbody></table></div>; }
