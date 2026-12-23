import { FormEvent, useCallback, useEffect, useState } from "react";
import { ClipboardList, Factory, LogOut, Package, RefreshCw, LayoutDashboard, Plus, CheckCircle2 } from "lucide-react";

const API = (import.meta as any).env.VITE_API_URL || "http://localhost:8000";
type User = { id: number; full_name: string; email: string; role: string };
type Row = Record<string, any>;

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem("ct_token") || "");
  const [user, setUser] = useState<User | null>(null);
  const [page, setPage] = useState("dashboard");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [balances, setBalances] = useState<Row[]>([]);
  const [materials, setMaterials] = useState<Row[]>([]);
  const [variants, setVariants] = useState<Row[]>([]);
  const [orders, setOrders] = useState<Row[]>([]);
  const [production, setProduction] = useState<Row[]>([]);
  const [orderItems, setOrderItems] = useState<Row[]>([]);
  const [entries, setEntries] = useState<Row[]>([]);
  const [assignments, setAssignments] = useState<Row[]>([]);
  const [catalog, setCatalog] = useState<Row[]>([]);
  const [myOrders, setMyOrders] = useState<Row[]>([]);
  const [material, setMaterial] = useState({code:"",name:"",unit:"unidad"});
  const [movement, setMovement] = useState({type:"MATERIAL",id:"",kind:"RECEIPT",quantity:"1",note:""});
  const [orderForm, setOrderForm] = useState({code:"",variant_id:"",target_quantity:"1"});
  const [assignment, setAssignment] = useState({production_order_item_id:"",employee_id:"",assigned_quantity:"1"});
  const [entry, setEntry] = useState({assignment_id:"",production_date:new Date().toISOString().slice(0,10),reported_quantity:"1"});

  const api = useCallback(async <T,>(path:string, options:RequestInit={}):Promise<T> => {
    if (token === "demo-token") {
      const data: Record<string, unknown> = {
        "/auth/me": {id:1,full_name:"María López",email:"demo@controltaller.app",role:"ADMIN"},
        "/production/assignments": [{id:21,assigned_quantity:80,employee_id:3}],
        "/inventory/balances": [
          {id:1,item_type:"MATERIAL",code:"AC-304",name:"Acero inoxidable 304",unit:"kg",quantity:"125.500"},
          {id:2,item_type:"MATERIAL",code:"MNG-01",name:"Mangos de madera",unit:"unidad",quantity:"240"},
          {id:3,item_type:"VARIANT",code:"MATE-INOX-N",name:"Mate acero negro",unit:"unidad",quantity:"36"},
          {id:4,item_type:"VARIANT",code:"MATE-INOX-CR",name:"Mate acero crudo",unit:"unidad",quantity:"52"}
        ],
        "/inventory/materials": [{id:1,code:"AC-304",name:"Acero inoxidable 304",unit:"kg"},{id:2,code:"MNG-01",name:"Mangos de madera",unit:"unidad"}],
        "/orders": [
          {id:1042,customer_id:8,status:"CONFIRMED",total:"385000",created_at:"2026-12-22"},
          {id:1041,customer_id:5,status:"PENDING_REVIEW",total:"192500",created_at:"2026-12-22"},
          {id:1040,customer_id:2,status:"IN_PRODUCTION",total:"520000",created_at:"2026-12-21"}
        ],
        "/production/orders": [{id:71,code:"OP-0071",status:"IN_PROGRESS",created_at:"2026-12-22"},{id:70,code:"OP-0070",status:"DRAFT",created_at:"2026-12-21"}],
        "/production/daily-entries": [{id:301,assignment_id:21,production_date:"2026-12-23",reported_quantity:"24",status:"SUBMITTED"},{id:300,assignment_id:20,production_date:"2026-12-22",reported_quantity:"18",status:"APPROVED"}],
        "/catalog": [{id:1,name:"Mate de acero inoxidable",description:"Línea térmica de acero",variants:[{id:11,name:"Negro",sku:"MATE-INOX-N",price:"12500"},{id:12,name:"Crudo",sku:"MATE-INOX-CR",price:"11900"}]},{id:2,name:"Mate clásico",description:"Terminación artesanal",variants:[{id:13,name:"Madera clara",sku:"MATE-CLA-M",price:"9800"}]}],
        "/production/order-items": [{id:91,production_order_id:71,order_code:"OP-0071",order_status:"IN_PROGRESS",variant_id:11,sku:"MATE-INOX-N",variant_name:"Negro",target_quantity:"100"},{id:90,production_order_id:70,order_code:"OP-0070",order_status:"DRAFT",variant_id:12,sku:"MATE-INOX-CR",variant_name:"Crudo",target_quantity:"60"}],
        "/customer/orders": [{id:1042,status:"CONFIRMED",total:"385000",created_at:"2026-12-22"}]
      };
      if (options.method && options.method !== "GET") return {id:999,status:"OK"} as T;
      return (data[path] ?? []) as T;
    }
    const res = await fetch(`${API}/api/v1${path}`, { ...options, headers:{"Content-Type":"application/json", ...(token?{Authorization:`Bearer ${token}`}:{}), ...options.headers} });
    const body = await res.json().catch(()=>({}));
    if (!res.ok) throw new Error(body.detail || "Error de conexión con la API");
    return body as T;
  },[token]);

  const load = useCallback(async () => {
    if (!token) return;
    try {
      const me = await api<User>("/auth/me"); setUser(me);
      if (me.role === "CUSTOMER") {
        const [cat, mine] = await Promise.all([api<Row[]>("/catalog"),api<Row[]>("/customer/orders")]);
        setCatalog(cat); setMyOrders(mine);
      } else if (me.role === "ADMIN" || me.role === "SUPERVISOR" || me.role === "EMPLOYEE") {
        setAssignments(await api<Row[]>("/production/assignments"));
        if (me.role !== "EMPLOYEE") {
          const [b,m,o,p,e,cat,items] = await Promise.all([api<Row[]>("/inventory/balances"),api<Row[]>("/inventory/materials"),api<Row[]>("/orders"),api<Row[]>("/production/orders"),api<Row[]>("/production/daily-entries"),api<Row[]>("/catalog"),api<Row[]>("/production/order-items")]);
          setBalances(b); setMaterials(m); setOrders(o); setProduction(p); setEntries(e);
          setVariants(cat.flatMap((x:Row)=>(x.variants||[]).map((v:Row)=>({...v,product_name:x.name})))); setOrderItems(items);
        }
      }
      setError("");
    } catch (e) { setError(e instanceof Error?e.message:"Error"); }
  },[token,api]);
  useEffect(()=>{void load();},[load]);

  async function run(fn:()=>Promise<unknown>) {
    setBusy(true);setError("");
    try {await fn();await load();}
    catch(e){setError(e instanceof Error?e.message:"Error");}
    finally{setBusy(false);}
  }
  function logout(){localStorage.removeItem("ct_token");setToken("");setUser(null);}
  async function login(e:FormEvent){
    e.preventDefault();setBusy(true);setError("");
    try {
      if (email.trim().toLowerCase()==="demo@controltaller.app" && password==="demo1234") {
        localStorage.setItem("ct_token","demo-token");setToken("demo-token");
        setUser({id:1,full_name:"María López",email:"demo@controltaller.app",role:"ADMIN"});
      } else {
        const result=await api<{access_token:string;user:User}>("/auth/login",{method:"POST",body:JSON.stringify({email,password})});
        localStorage.setItem("ct_token",result.access_token);setToken(result.access_token);setUser(result.user);
      }
    } catch(err){setError(err instanceof Error?err.message:"No se pudo ingresar");}
    finally{setBusy(false);}
  }

  if(!token || !user) return <main className="login-screen"><form className="login-card" onSubmit={login}>
    <div className="brand-mark">CT</div><span className="eyebrow">GESTIÓN DE PRODUCCIÓN</span><h1>ControlTaller</h1>
    <p>Ingresá con tu usuario y contraseña.</p><div className="demo-credentials"><strong>Demo de muestra</strong><span>demo@controltaller.app</span><span>Clave: demo1234</span></div><label>Email<input type="email" value={email} onChange={e=>setEmail(e.target.value)} required/></label>
    <label>Contraseña<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required/></label>
    {error&&<div className="error">{error}</div>}<button disabled={busy}>{busy?"Ingresando...":"Ingresar"}</button>
  </form></main>;

  const manager=user.role==="ADMIN"||user.role==="SUPERVISOR";
  const nav=[["dashboard","Resumen",LayoutDashboard],["orders","Pedidos",ClipboardList],["inventory","Inventario",Package],["production","Producción",Factory]] as const;
  return <main className="shell"><aside className="sidebar"><div className="brand-mark">CT</div><div className="brand-name">ControlTaller</div><p className="brand-caption">GESTIÓN DE PRODUCCIÓN</p>
    <nav>{nav.filter(([id])=>manager||user.role==="CUSTOMER"&&["dashboard","orders"].includes(id)||user.role==="EMPLOYEE"&&["dashboard","production"].includes(id)).map(([id,label,Icon])=><button key={id} className={page===id?"nav-item active":"nav-item"} onClick={()=>setPage(id)}><Icon size={17}/>{label}</button>)}</nav>
    <div className="sidebar-footer"><strong>{user.full_name}</strong><span>{user.role}</span><button className="logout" onClick={logout}><LogOut size={15}/> Cerrar sesión</button></div>
  </aside><section className="content">
    <header className="topbar"><div><span className="eyebrow">PANEL DE CONTROL {token==="demo-token"&&" · DEMOSTRACIÓN"}</span><h1>{nav.find(x=>x[0]===page)?.[1]}</h1></div><div className="header-actions"><span className="user-chip">{user.role}</span><button className="icon-button" onClick={()=>void load()}><RefreshCw size={17}/></button></div></header>
    {token==="demo-token"&&<div className="demo-banner">MODO DEMOSTRACIÓN · Datos ficticios. Las operaciones no se guardan.</div>}{error&&<div className="error banner">{error}</div>}
    {page==="dashboard"&&user.role==="CUSTOMER"&&<><Section title="Catálogo" subtitle="Seleccioná una variante para realizar tu pedido."/><div className="catalog-grid">{catalog.map(p=><article className="catalog-card" key={p.id}><h3>{p.name}</h3><p>{p.description}</p>{(p.variants||[]).map((v:Row)=><div className="catalog-variant" key={v.id}><span>{v.name} · {v.sku} · $ {v.price}</span><button className="small-button" onClick={()=>void run(()=>api("/customer/orders",{method:"POST",body:JSON.stringify({items:[{variant_id:v.id,quantity:1}]})}))}>Pedir 1</button></div>)}</article>)}</div></>}
    {page==="dashboard"&&user.role!=="CUSTOMER"&&<><section className="welcome"><div><span className="eyebrow light">CONTROL DE OPERACIONES</span><h2>Todo el taller,<br/>en un solo lugar.</h2><p>Pedidos, inventario y producción conectados.</p></div><Factory size={70}/></section><div className="stats-grid"><Stat label="Pedidos" value={orders.length}/><Stat label="Materiales" value={materials.length}/><Stat label="Órdenes" value={production.length}/><Stat label="Partes pendientes" value={entries.filter(x=>x.status==="SUBMITTED").length}/></div></>}
    {page==="orders"&&(user.role==="CUSTOMER"?<><Section title="Mis pedidos" subtitle="Historial de pedidos enviados."/><Table rows={myOrders} cols={[["Pedido","id"],["Estado","status"],["Total","total"],["Fecha","created_at"]]}/></>:<><Section title="Pedidos recibidos" subtitle="Pedidos comerciales de clientes."/><Table rows={orders} cols={[["Pedido","id"],["Cliente","customer_id"],["Estado","status"],["Total","total"],["Fecha","created_at"]]}/></>)}
    {page==="inventory"&&manager&&<><Section title="Inventario" subtitle="Stock de materias primas e insumos y productos terminados."/>
      <div className="panel"><h3>Alta de material</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void run(()=>api("/inventory/materials",{method:"POST",body:JSON.stringify(material)}));}}><input placeholder="Código" value={material.code} onChange={e=>setMaterial({...material,code:e.target.value})} required/><input placeholder="Nombre" value={material.name} onChange={e=>setMaterial({...material,name:e.target.value})} required/><input placeholder="Unidad" value={material.unit} onChange={e=>setMaterial({...material,unit:e.target.value})}/><button disabled={busy}><Plus size={15}/> Crear</button></form></div>
      <div className="panel"><h3>Movimiento de stock</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void run(()=>api(`/inventory/${movement.type==="MATERIAL"?"materials":"variants"}/${movement.id}/movements`,{method:"POST",body:JSON.stringify({movement_type:movement.kind,quantity:movement.quantity,note:movement.note})}));}}>
        <select value={movement.type} onChange={e=>setMovement({...movement,type:e.target.value,id:""})}><option value="MATERIAL">Material</option><option value="VARIANT">Producto terminado</option></select>
        <select value={movement.id} onChange={e=>setMovement({...movement,id:e.target.value})} required><option value="">Artículo</option>{(movement.type==="MATERIAL"?materials:variants).map(x=><option key={x.id} value={x.id}>{x.code||x.sku} · {x.name}</option>)}</select>
        <select value={movement.kind} onChange={e=>setMovement({...movement,kind:e.target.value})}><option value="RECEIPT">Entrada</option><option value="ISSUE">Salida</option></select><input type="number" min="0.001" step="0.001" value={movement.quantity} onChange={e=>setMovement({...movement,quantity:e.target.value})}/><input placeholder="Observación" value={movement.note} onChange={e=>setMovement({...movement,note:e.target.value})}/><button disabled={busy}>Registrar</button></form></div>
      <Table rows={balances} cols={[["Tipo","item_type"],["Código","code"],["Artículo","name"],["Unidad","unit"],["Stock","quantity"]]}/>
    </>}
    {page==="production"&&<><Section title="Producción" subtitle="Órdenes, asignaciones y partes diarios."/>
      {manager&&<div className="panel"><h3>Nueva orden</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void run(()=>api("/production/orders",{method:"POST",body:JSON.stringify({code:orderForm.code,items:[{variant_id:Number(orderForm.variant_id),target_quantity:orderForm.target_quantity}]})}));}}><input placeholder="Código" value={orderForm.code} onChange={e=>setOrderForm({...orderForm,code:e.target.value})} required/><select value={orderForm.variant_id} onChange={e=>setOrderForm({...orderForm,variant_id:e.target.value})} required><option value="">Variante</option>{variants.map(v=><option key={v.id} value={v.id}>{v.sku} · {v.product_name} {v.name}</option>)}</select><input type="number" min="0.001" step="0.001" value={orderForm.target_quantity} onChange={e=>setOrderForm({...orderForm,target_quantity:e.target.value})}/><button disabled={busy}>Crear orden</button></form></div>}
      {manager&&<div className="panel"><h3>Asignar orden (IDs de orden/empleado)</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void run(()=>api("/production/assignments",{method:"POST",body:JSON.stringify({...assignment,production_order_item_id:Number(assignment.production_order_item_id),employee_id:Number(assignment.employee_id)})}));}}><select value={assignment.production_order_item_id} onChange={e=>setAssignment({...assignment,production_order_item_id:e.target.value})} required><option value="">Ítem de orden</option>{orderItems.filter(x=>x.order_status!=="DRAFT"&&x.order_status!=="CANCELLED").map(x=><option key={x.id} value={x.id}>#{x.id} · {x.order_code} · {x.sku} · objetivo {x.target_quantity}</option>)}</select><input type="number" placeholder="ID empleado" value={assignment.employee_id} onChange={e=>setAssignment({...assignment,employee_id:e.target.value})} required/><input type="number" min="0.001" step="0.001" value={assignment.assigned_quantity} onChange={e=>setAssignment({...assignment,assigned_quantity:e.target.value})}/><button>Asignar</button></form></div>}
      <div className="panel"><h3>Parte diario</h3><form className="inline-form" onSubmit={e=>{e.preventDefault();void run(()=>api("/production/daily-entries",{method:"POST",body:JSON.stringify({...entry,assignment_id:Number(entry.assignment_id)})}));}}><select value={entry.assignment_id} onChange={e=>setEntry({...entry,assignment_id:e.target.value})} required><option value="">Asignación</option>{assignments.map(x=><option key={x.id} value={x.id}>#{x.id} · {x.assigned_quantity} unidades</option>)}</select><input type="date" value={entry.production_date} onChange={e=>setEntry({...entry,production_date:e.target.value})}/><input type="number" min="0.001" step="0.001" value={entry.reported_quantity} onChange={e=>setEntry({...entry,reported_quantity:e.target.value})}/><button>Enviar parte</button></form></div>
      {manager&&<><Section title="Órdenes activas" subtitle="Órdenes de fabricación."/><div className="table-wrap"><table><thead><tr><th>Orden</th><th>Estado</th><th>Fecha</th><th></th></tr></thead><tbody>{production.map(x=><tr key={x.id}><td>{x.code}</td><td>{x.status}</td><td>{x.created_at}</td><td>{x.status==="DRAFT"&&<button className="small-button" onClick={()=>void run(()=>api(`/production/orders/${x.id}/release`,{method:"POST"}))}>Liberar</button>}</td></tr>)}</tbody></table></div><Section title="Revisión de partes" subtitle="La aprobación ingresa las unidades al stock terminado."/><div className="table-wrap"><table><thead><tr><th>Parte</th><th>Asignación</th><th>Fecha</th><th>Informado</th><th>Estado</th><th></th></tr></thead><tbody>{entries.map(x=><tr key={x.id}><td>#{x.id}</td><td>{x.assignment_id}</td><td>{x.production_date}</td><td>{x.reported_quantity}</td><td>{x.status}</td><td>{x.status==="SUBMITTED"&&<button className="small-button" onClick={()=>{const n=window.prompt("Cantidad aprobada",String(x.reported_quantity));if(n!==null)void run(()=>api(`/production/daily-entries/${x.id}/review`,{method:"POST",body:JSON.stringify({approved_quantity:n})}));}}><CheckCircle2 size={14}/> Aprobar</button>}</td></tr>)}</tbody></table></div></>}
    </>}
  </section></main>;
}

function Section({title,subtitle}:{title:string;subtitle:string}){return <div className="section-heading"><span className="eyebrow">CONTROLTALLER</span><h2>{title}</h2><p>{subtitle}</p></div>}
function Stat({label,value}:{label:string;value:number}){return <article className="stat-card"><span>{label}</span><strong>{value}</strong></article>}
function Table({rows,cols}:{rows:Row[];cols:[string,string][]}){return <div className="table-wrap"><table><thead><tr>{cols.map(c=><th key={c[1]}>{c[0]}</th>)}</tr></thead><tbody>{rows.length===0?<tr><td colSpan={cols.length} className="empty">Todavía no hay registros.</td></tr>:rows.map((r,i)=><tr key={r.id??i}>{cols.map(c=><td key={c[1]}>{String(r[c[1]]??"—")}</td>)}</tr>)}</tbody></table></div>}
