const $ = (s) => document.querySelector(s);
// Set PARTYDECOR_API_BASE in frontend/app-config.js after deploying the backend.
const API_BASE = String(window.PARTYDECOR_API_BASE || "").replace(/\/$/, "");
const state = {token:localStorage.getItem("pd_token"), page:"dashboard", products:[], cart:[], category:"All", productQuery:""};
const money = n => "Rs. " + Number(n||0).toLocaleString("en-LK",{maximumFractionDigits:2});
const api = async (url, options={}) => {
  const headers = {...(options.headers||{})};
  if(state.token) headers.Authorization = "Bearer " + state.token;
  if(options.body && !(options.body instanceof FormData)) headers["Content-Type"]="application/json";
  const res = await fetch(API_BASE+"/api"+url,{...options,headers});
  const data = await res.json().catch(()=>({}));
  if(!res.ok) throw new Error(data.detail || "Request failed");
  return data;
};
function toast(msg){const el=$("#toast");el.textContent=msg;el.classList.add("show");setTimeout(()=>el.classList.remove("show"),2600)}
function showLogin(){ $("#loginScreen").classList.remove("hidden");$("#app").classList.add("hidden"); }
function showApp(){ $("#loginScreen").classList.add("hidden");$("#app").classList.remove("hidden"); }
$("#loginForm").addEventListener("submit",async e=>{e.preventDefault();$("#loginError").textContent="";try{const d=await api("/auth/login",{method:"POST",body:JSON.stringify({email:$("#email").value,password:$("#password").value})});state.token=d.access_token;localStorage.setItem("pd_token",state.token);$("#storeName").textContent=d.tenant.name;showApp();await loadPage("dashboard")}catch(err){$("#loginError").textContent=err.message}});
$("#logoutBtn").onclick=()=>{state.token=null;localStorage.removeItem("pd_token");showLogin()};
const navToggle=$("#navToggle"), navScrim=$("#navScrim"), sidebar=document.querySelector(".sidebar");
function closeMobileNav(){sidebar.classList.remove("mobile-open");navScrim.hidden=true;navToggle.setAttribute("aria-expanded","false");navToggle.setAttribute("aria-label","Open navigation menu")}
function openMobileNav(){sidebar.classList.add("mobile-open");navScrim.hidden=false;navToggle.setAttribute("aria-expanded","true");navToggle.setAttribute("aria-label","Close navigation menu");const first=sidebar.querySelector(".nav-item");if(first)first.focus()}
navToggle.addEventListener("click",()=>sidebar.classList.contains("mobile-open")?closeMobileNav():openMobileNav());
navScrim.addEventListener("click",closeMobileNav);
$("#nav").addEventListener("click",e=>{const b=e.target.closest("[data-page]");if(b){closeMobileNav();loadPage(b.dataset.page)}});
document.addEventListener("keydown",e=>{
 if(e.key==="F3"){e.preventDefault();if(state.page!=="pos")loadPage("pos").then(()=>$("#posSearch")?.focus());else $("#posSearch")?.focus()}
 if(e.key==="F9"&&state.page==="pos"){e.preventDefault();previewBill()}
 if(e.key==="Escape"&&!document.querySelector(".modal-backdrop")&&!document.querySelector(".bill-preview-backdrop"))closeMobileNav()
 if(e.key==="Tab"&&document.querySelector(".modal-backdrop")){
  const modalEl=document.querySelector(".modal-backdrop .modal");
  const focusable=[...modalEl.querySelectorAll('button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')];
  if(!focusable.length)return;
  const first=focusable[0],last=focusable[focusable.length-1];
  if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}
  else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}
 }
});
$("#globalSearch").addEventListener("keydown",e=>{if(e.key==="Enter"){loadPage("pos");setTimeout(()=>{const q=e.target.value.toLowerCase();document.querySelectorAll(".product-card").forEach(c=>c.style.display=c.dataset.search.includes(q)?"":"none")},150)}});
function heading(title,subtitle,action=""){return `<div class="page-heading"><div><h1>${title}</h1><div class="subheading">${subtitle||""}</div></div>${action}</div>`}
function stat(label,value,icon,cls){return `<div class="stat"><div class="stat-icon ${cls}">${icon}</div><div><small>${label}</small><strong>${value}</strong></div></div>`}
function table(headers,rows){return `<div class="table-wrap"><table class="data-table"><thead><tr>${headers.map(x=>`<th>${x}</th>`).join("")}</tr></thead><tbody>${rows.length?rows.join(""):`<tr><td colspan="${headers.length}" class="empty">No records found</td></tr>`}</tbody></table></div>`}
async function loadPage(page){
  state.page=page;document.title=({dashboard:"Dashboard",pos:"Sales",products:"Products & Packages",bookings:"Event Orders",inventory:"Inventory",customers:"Customers",suppliers:"Suppliers",purchases:"Purchases",reports:"Reports",settings:"Settings"}[page]||"POS")+" | PartyDecor POS";
  document.querySelectorAll(".nav-item").forEach(b=>{const active=b.dataset.page===page;b.classList.toggle("active",active);if(active)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current")});
  const p=$("#page");p.innerHTML='<div class="empty">Loading…</div>';
  try{
    if(page==="dashboard") await dashboard(p);
    if(page==="pos") await pos(p);
    if(page==="products") await productsPage(p);
    if(page==="bookings") await bookingsPage(p);
    if(page==="inventory") await inventoryPage(p);
    if(page==="customers") await customersPage(p);
    if(page==="suppliers") await suppliersPage(p);
    if(page==="purchases") await purchasesPage(p);
    if(page==="reports") await reportsPage(p);
    if(page==="settings") settingsPage(p);
  }catch(e){p.innerHTML=`<div class="panel error">${e.message}</div>`;if(e.message.toLowerCase().includes("log in")){state.token=null;localStorage.removeItem("pd_token");showLogin()}}
}
async function dashboard(p){
 const d=await api("/dashboard");
 p.innerHTML=heading("Dashboard","Welcome back. Here's what's happening at your store.")+
 `<div class="cards">${stat("Today's Sales",money(d.today_sales),"▣","lav")}${stat("Orders Today",d.orders_today,"▤","mint")}${stat("Upcoming Events",d.upcoming_events,"▦","peach")}${stat("Low Stock Items",d.low_stock,"◇","sky")}</div>
 <div class="dashboard-grid"><div class="panel"><h3>Sales Overview <span class="muted">(Recent transactions)</span></h3><div class="chart" id="salesChart"></div></div>
 <div class="panel"><h3>Upcoming Events</h3>${d.events.length?d.events.map(x=>`<div class="event-row"><div><span class="event-dot"></span><span class="event-title">${esc(x.event_name)}</span><div class="event-meta">${esc(x.customer)} · ${x.time}</div></div><span class="badge purple">${x.date}</span></div>`).join(""):'<div class="empty">No upcoming events</div>'}</div></div>
 <div class="panel" style="margin-top:18px"><h3>Quick actions</h3><div class="toolbar"><button class="btn primary" data-go="pos">＋ New Sale</button><button class="btn" data-go="bookings">＋ New Booking</button><button class="btn" data-go="products">＋ Add Product</button></div></div>`;
 const vals=d.recent_sales.length?d.recent_sales.map(x=>x.total):[12000,18000,15000,26000,22000,31000,28000];
 const max=Math.max(...vals,1), pts=vals.map((v,i)=>`${30+i*(330/Math.max(vals.length-1,1))},${165-(v/max)*130}`).join(" ");
 $("#salesChart").innerHTML=`<svg viewBox="0 0 390 190" role="img" aria-label="Recent sales chart"><defs><linearGradient id="fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#9b65df" stop-opacity=".35"/><stop offset="1" stop-color="#9b65df" stop-opacity="0"/></linearGradient></defs>${[35,75,115,155].map(y=>`<line x1="25" y1="${y}" x2="370" y2="${y}" stroke="#eee9f5"/>`).join("")}<polygon points="30,165 ${pts} 360,165" fill="url(#fill)"/><polyline points="${pts}" fill="none" stroke="#8546d2" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>${vals.map((v,i)=>`<circle cx="${30+i*(330/Math.max(vals.length-1,1))}" cy="${165-(v/max)*130}" r="4" fill="#8546d2"/>`).join("")}</svg>`;
 p.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>loadPage(b.dataset.go));
}
async function pos(p){
 state.products=await api("/products");
 p.innerHTML=heading("POS – Sales","Search items, preview the bill and confirm checkout.")+
 `<div class="pos-layout"><div><div class="field pos-search"><label for="posSearch">Search products / packages</label><input id="posSearch" type="search" placeholder="Type item name or category… (F3)" autocomplete="off"></div><div class="category-tabs">${["All","Decoration Packages","Balloons","Backdrops","Props","Accessories"].map(c=>`<button class="tab ${state.category===c?"active":""}" data-cat="${c}">${c}</button>`).join("")}</div><div class="product-grid" id="productGrid"></div></div><div class="panel bill"><h3>Current Bill <span class="muted" style="float:right"># New</span></h3><div id="billLines"></div><div class="field" style="margin-top:12px"><label for="saleCustomer">Customer name</label><input id="saleCustomer" placeholder="Walk-in customer" value="Walk-in customer"></div><div class="field" style="margin-top:10px"><label for="saleDiscount">Discount (Rs.)</label><input id="saleDiscount" type="number" min="0" step="0.01" value="0"></div><div class="field" style="margin-top:10px"><label for="saleMethod">Payment method</label><select id="saleMethod"><option>Cash</option><option>Card</option><option>Bank Transfer</option><option>Online</option></select></div><div class="bill-total"><span>Total</span><span id="billTotal">Rs. 0</span></div><button class="btn full" id="previewBtn" type="button">▤ Preview Bill (F9)</button><button class="btn primary full" id="payBtn" type="button" style="margin-top:8px">▣ Complete Sale</button><button class="btn full" id="clearCart" type="button" style="margin-top:8px">Clear bill</button></div></div>`;
 p.querySelectorAll("[data-cat]").forEach(b=>b.onclick=()=>{state.category=b.dataset.cat;p.querySelectorAll("[data-cat]").forEach(x=>x.classList.toggle("active",x===b));renderProducts()});
 renderProducts();renderCart();
 $("#posSearch").value=state.productQuery;
 $("#posSearch").oninput=e=>{state.productQuery=e.target.value;renderProducts()};
 $("#clearCart").onclick=()=>{if(!state.cart.length)return;if(confirm("Clear all items from this bill?")){state.cart=[];renderCart()}};
 $("#saleDiscount").oninput=renderCart;
 $("#previewBtn").onclick=previewBill;
 $("#payBtn").onclick=previewBill;
}
function renderProducts(){
 const grid=$("#productGrid");if(!grid)return;
 const q=(state.productQuery||"").trim().toLowerCase();
 const rows=state.products.filter(x=>(state.category==="All"||x.category===state.category)&&(!q||(x.name+" "+x.category+" "+x.kind).toLowerCase().includes(q)));
 grid.innerHTML=rows.map(x=>`<button type="button" class="product-card" data-search="${esc((x.name+" "+x.category).toLowerCase())}" data-id="${x.id}"><div class="product-art" aria-hidden="true">${x.kind==="package"?"🎈":x.category==="Balloons"?"🎈":x.category==="Props"?"🎂":"🎀"}</div><h4>${esc(x.name)}</h4><div class="price">${money(x.price)}</div><small>${x.kind==="package"?"Package":`Stock: ${x.stock}`}</small></button>`).join("")||'<div class="empty">No products in this category</div>';
 if(!rows.length)grid.innerHTML='<div class="empty">No matching products. Try another search.</div>';
 grid.querySelectorAll("[data-id]").forEach(c=>c.onclick=()=>{const x=state.products.find(z=>z.id==c.dataset.id);if(x.kind==="product"&&x.stock<1){toast("This item is out of stock");return}const line=state.cart.find(z=>z.id===x.id);if(line){if(x.kind==="product"&&line.qty>=x.stock){toast("Maximum available stock reached");return}line.qty++}else state.cart.push({...x,qty:1});renderCart()});
}
function renderCart(){
 const el=$("#billLines");if(!el)return;
 el.innerHTML=state.cart.map(x=>`<div class="bill-line"><div><b>${esc(x.name)}</b><small>${money(x.price)} each</small><div class="qty"><button type="button" aria-label="Decrease quantity of ${esc(x.name)}" data-dec="${x.id}">−</button><span aria-live="polite">${x.qty}</span><button type="button" aria-label="Increase quantity of ${esc(x.name)}" data-inc="${x.id}">＋</button></div></div><b>${money(x.price*x.qty)}</b></div>`).join("")||'<div class="empty">Your bill is empty</div>';
 el.querySelectorAll("[data-dec]").forEach(b=>b.onclick=()=>{const x=state.cart.find(z=>z.id==b.dataset.dec);x.qty--;if(x.qty<=0)state.cart=state.cart.filter(z=>z.id!==x.id);renderCart()});
 el.querySelectorAll("[data-inc]").forEach(b=>b.onclick=()=>{const x=state.cart.find(z=>z.id==b.dataset.inc);const prod=state.products.find(z=>z.id===x.id);if(prod.kind==="product"&&x.qty>=prod.stock){toast("Maximum available stock reached");return}x.qty++;renderCart()});
 const subtotal=state.cart.reduce((a,x)=>a+x.price*x.qty,0),discount=Math.max(0,Number($("#saleDiscount")?.value||0));
 $("#billTotal").textContent=money(Math.max(0,subtotal-discount));
 const preview=$("#previewBtn");if(preview)preview.disabled=!state.cart.length;
 const pay=$("#payBtn");if(pay)pay.disabled=!state.cart.length;
}
function billSnapshot(){
 const subtotal=state.cart.reduce((a,x)=>a+x.price*x.qty,0);
 const discount=Number($("#saleDiscount")?.value||0);
 return {subtotal,discount,total:subtotal-discount,customer:$("#saleCustomer")?.value.trim()||"Walk-in customer",method:$("#saleMethod")?.value||"Cash"};
}
function previewBill(){
 if(!state.cart.length){toast("Add items to the bill first");return}
 const d=billSnapshot();
 if(!Number.isFinite(d.discount)||d.discount<0||d.discount>d.subtotal){toast("Enter a valid discount not greater than the subtotal");$("#saleDiscount")?.focus();return}
 const returnFocus=document.activeElement;
 const wrap=document.createElement("div");wrap.className="bill-preview-backdrop";
 wrap.innerHTML=`<section class="bill-preview" role="dialog" aria-modal="true" aria-labelledby="billPreviewTitle" tabindex="-1"><div class="preview-head"><div><h2 id="billPreviewTitle">Bill Preview</h2><p>Review the details before completing this sale.</p></div><button type="button" class="preview-close" aria-label="Close bill preview">×</button></div><div class="preview-store"><strong id="previewStoreName">PartyDecor</strong><span>Sales invoice preview</span></div><div class="preview-meta"><span><b>Customer</b>${esc(d.customer)}</span><span><b>Date</b>${new Date().toLocaleString()}</span><span><b>Payment</b>${esc(d.method)}</span></div><div class="table-wrap"><table class="data-table"><thead><tr><th>Item</th><th>Qty</th><th>Unit price</th><th class="text-right">Amount</th></tr></thead><tbody>${state.cart.map(x=>`<tr><td>${esc(x.name)}</td><td>${x.qty}</td><td>${money(x.price)}</td><td class="text-right">${money(x.price*x.qty)}</td></tr>`).join("")}</tbody></table></div><div class="preview-totals"><div><span>Subtotal</span><b>${money(d.subtotal)}</b></div><div><span>Discount</span><b>− ${money(d.discount)}</b></div><div class="grand-total"><span>Total payable</span><b>${money(d.total)}</b></div></div><p class="preview-note">This is a preview only. Stock will be updated after you confirm the sale.</p><div class="preview-actions"><button type="button" class="btn" data-preview-print>Print preview</button><button type="button" class="btn" data-preview-back>Back to edit</button><button type="button" class="btn primary" data-preview-confirm>Confirm sale</button></div></section>`;
 document.body.appendChild(wrap);
 const close=()=>{wrap.remove();if(returnFocus&&returnFocus.focus)returnFocus.focus()};
 wrap.querySelector(".preview-close").onclick=close;wrap.querySelector("[data-preview-back]").onclick=close;wrap.addEventListener("click",e=>{if(e.target===wrap)close()});
 wrap.addEventListener("keydown",e=>{if(e.key==="Escape"){e.stopPropagation();close();return}if(e.key==="Tab"){const f=[...wrap.querySelectorAll('button:not([disabled])')];if(!f.length)return;if(e.shiftKey&&document.activeElement===f[0]){e.preventDefault();f[f.length-1].focus()}else if(!e.shiftKey&&document.activeElement===f[f.length-1]){e.preventDefault();f[0].focus()}}});
 wrap.querySelector("#previewStoreName").textContent=$("#storeName")?.textContent||"PartyDecor";
 wrap.querySelector("[data-preview-print]").onclick=()=>printBillPreview(d);
 wrap.querySelector("[data-preview-confirm]").onclick=async()=>{close();await checkout()};
 wrap.querySelector(".bill-preview").focus();
}
function printBillPreview(d){
 const w=window.open("","_blank","width=720,height=800");if(!w){toast("Allow pop-ups to print the bill");return}
 const rows=state.cart.map(x=>`<tr><td>${esc(x.name)}</td><td>${x.qty}</td><td>${money(x.price)}</td><td>${money(x.price*x.qty)}</td></tr>`).join("");
 w.document.write(`<!doctype html><html><head><meta charset="utf-8"><title>Bill Preview</title><style>body{font:14px Arial,sans-serif;padding:28px;color:#222}h1{text-align:center;margin-bottom:4px}p{text-align:center;color:#666}table{width:100%;border-collapse:collapse;margin-top:22px}th,td{padding:10px 6px;border-bottom:1px solid #ddd;text-align:left}.totals{margin:20px 0 0 auto;width:260px}.totals div{display:flex;justify-content:space-between;padding:6px}.grand{font-size:18px;border-top:2px solid #333;font-weight:bold}</style></head><body><h1>${esc($("#storeName")?.textContent||"PartyDecor")}</h1><p>Bill preview · ${new Date().toLocaleString()}</p><p>Customer: ${esc(d.customer)} · Payment: ${esc(d.method)}</p><table><thead><tr><th>Item</th><th>Qty</th><th>Unit price</th><th>Amount</th></tr></thead><tbody>${rows}</tbody></table><div class="totals"><div><span>Subtotal</span><b>${money(d.subtotal)}</b></div><div><span>Discount</span><b>− ${money(d.discount)}</b></div><div class="grand"><span>Total</span><b>${money(d.total)}</b></div></div><p>Preview only — sale not yet completed.</p><script>window.onload=()=>window.print()<\/script></body></html>`);w.document.close();
}
async function checkout(){
 if(!state.cart.length){toast("Add items to the bill first");return}
 const discount=Number($("#saleDiscount").value||0);
 const subtotal=state.cart.reduce((a,x)=>a+x.price*x.qty,0);
 if(!Number.isFinite(discount)||discount<0||discount>subtotal){toast("Enter a valid discount not greater than the subtotal");return}
 try{const d=await api("/sales",{method:"POST",body:JSON.stringify({customer_name:$("#saleCustomer").value||"Walk-in customer",discount,payment_method:$("#saleMethod").value,items:state.cart.map(x=>({product_id:x.id,quantity:x.qty}))})});
 state.cart=[];toast(`Sale completed · ${d.invoice_number} · ${money(d.total)}`);await loadPage("pos");
 }catch(e){toast(e.message)}
}
function modal(title,body,onSave){
 const previousFocus=document.activeElement;
 const wrap=document.createElement("div");wrap.className="modal-backdrop";
 wrap.innerHTML=`<div class="modal" role="dialog" aria-modal="true" aria-labelledby="dialogTitle" tabindex="-1"><h2 id="dialogTitle">${title}</h2>${body}<div class="modal-actions"><button class="btn" type="button" data-close>Cancel</button><button class="btn primary" type="button" data-save>Save</button></div></div>`;
 document.body.appendChild(wrap);
 const close=()=>{wrap.remove();if(previousFocus&&previousFocus.focus)previousFocus.focus()};
 wrap.querySelector("[data-close]").onclick=close;wrap.onclick=e=>{if(e.target===wrap)close()};
 wrap.addEventListener("keydown",e=>{if(e.key==="Escape"){e.stopPropagation();close()}});
 const firstField=wrap.querySelector("input,select,textarea,button");if(firstField)firstField.focus();
 wrap.querySelector("[data-save]").onclick=async()=>{try{await onSave(wrap);close()}catch(e){toast(e.message)}};
}
$("#registerBusiness").onclick=()=>modal("Create your business account",`<div class="form-grid"><div class="field full-row"><label>Business name</label><input name="business_name" required></div><div class="field full-row"><label>Owner name</label><input name="owner_name" required></div><div class="field full-row"><label>Email</label><input name="email" type="email" required></div><div class="field full-row"><label>Password (minimum 12 characters)</label><input name="password" type="password" minlength="12" required></div><div class="field full-row"><label>Business phone</label><input name="phone"></div></div><p class="muted">This creates a separate business workspace.</p>`,async w=>{const v=n=>w.querySelector(`[name="${n}"]`).value;await api("/auth/register",{method:"POST",body:JSON.stringify({business_name:v("business_name"),owner_name:v("owner_name"),email:v("email"),password:v("password"),phone:v("phone")})});toast("Business created. Please sign in.");});
async function productsPage(p){
 const rows=await api("/products");
 p.innerHTML=heading("Products & Packages","Manage decoration items, packages and selling prices.",'<button class="btn primary" id="addProduct">＋ Add New</button>')+
 `<div class="toolbar"><input id="productFilter" placeholder="Search products and packages…"></div><div id="productTable"></div>`;
 const draw=()=>{$("#productTable").innerHTML=table(["Item","Category","Type","Price","Stock","Status","Action"],rows.filter(x=>(x.name+" "+x.category).toLowerCase().includes(($("#productFilter").value||"").toLowerCase())).map(x=>`<tr><td><b>${esc(x.name)}</b></td><td>${esc(x.category)}</td><td>${x.kind}</td><td>${money(x.price)}</td><td>${x.kind==="package"?"—":x.stock}</td><td><span class="badge ${x.kind==="product"&&x.stock<=x.min_stock?"warn":""}">${x.kind==="package"?"Active":x.stock<=x.min_stock?"Low Stock":"In Stock"}</span></td></tr>`))};
 $("#productFilter").oninput=draw;draw();
 $("#productTable").addEventListener("click",e=>{const edit=e.target.closest("[data-edit]"),archive=e.target.closest("[data-archive]");if(archive){if(confirm("Archive this item?"))api(`/products/${archive.dataset.archive}`,{method:"DELETE"}).then(()=>loadPage("products")).catch(x=>toast(x.message));return}if(edit){const x=rows.find(r=>r.id==edit.dataset.edit);modal("Edit product",`<div class="form-grid"><div class="field full-row"><label>Name</label><input name="name" value="${esc(x.name)}" required></div><div class="field"><label>Category</label><input name="category" value="${esc(x.category)}"></div><div class="field"><label>Type</label><select name="kind"><option value="product" ${x.kind==="product"?"selected":""}>Product</option><option value="package" ${x.kind==="package"?"selected":""}>Package</option></select></div><div class="field"><label>Price</label><input name="price" type="number" min="0" value="${x.price}"></div><div class="field"><label>Stock</label><input name="stock" type="number" min="0" value="${x.stock}"></div><div class="field"><label>Minimum stock</label><input name="min_stock" type="number" min="0" value="${x.min_stock}"></div></div>`,async w=>{const v=n=>w.querySelector(`[name="${n}"]`).value;await api(`/products/${x.id}`,{method:"PUT",body:JSON.stringify({name:v("name"),category:v("category"),kind:v("kind"),price:Number(v("price")),stock:Number(v("stock")),min_stock:Number(v("min_stock"))})});toast("Product updated");loadPage("products")})}});
 $("#addProduct").onclick=()=>modal("Add product or package",`<div class="form-grid"><div class="field full-row"><label>Name</label><input name="name" required></div><div class="field"><label>Category</label><select name="category"><option>Decoration Packages</option><option>Balloons</option><option>Backdrops</option><option>Props</option><option>Accessories</option></select></div><div class="field"><label>Type</label><select name="kind"><option value="product">Product</option><option value="package">Package</option></select></div><div class="field"><label>Price (Rs.)</label><input name="price" type="number" min="0" required></div><div class="field"><label>Opening stock</label><input name="stock" type="number" min="0" value="0"></div><div class="field"><label>Minimum stock</label><input name="min_stock" type="number" min="0" value="5"></div></div>`,async w=>{const v=n=>w.querySelector(`[name="${n}"]`).value;await api("/products",{method:"POST",body:JSON.stringify({name:v("name"),category:v("category"),kind:v("kind"),price:Number(v("price")),stock:Number(v("stock")),min_stock:Number(v("min_stock"))})});toast("Product added");loadPage("products")});
}
async function bookingsPage(p){
 const rows=await api("/bookings");
 p.innerHTML=heading("Event Orders & Bookings","Plan birthday setups, track advances and outstanding balances.",'<button class="btn primary" id="newBooking">＋ New Booking</button>')+
 `<div class="toolbar"><select id="bookingFilter"><option>All</option><option>Upcoming</option><option>Completed</option><option>Cancelled</option></select></div><div id="bookingTable"></div>`;
 const draw=()=>$("#bookingTable").innerHTML=table(["Event","Customer","Event date","Time","Package","Total","Balance","Status","Actions"],rows.filter(x=>$("#bookingFilter").value==="All"||x.status===$("#bookingFilter").value).map(x=>`<tr><td><b>${esc(x.event_name)}</b><div class="muted">${esc(x.venue)}</div></td><td>${esc(x.customer)}</td><td>${x.event_date}</td><td>${x.event_time}</td><td>${esc(x.package_name)}</td><td>${money(x.total)}</td><td>${money(x.balance)}</td><td><span class="badge ${x.status==="Upcoming"?"purple":""}">${x.status}</span></td></tr>`));
 $("#bookingFilter").onchange=draw;draw();
 p.querySelectorAll("[data-payment]").forEach(b=>b.onclick=async()=>{const d=await api(`/bookings/${b.dataset.payment}`);modal("Booking details, status & payment",`<p><b>${esc(d.event_name)}</b> · ${esc(d.customer)}</p><p>Paid: ${money(d.advance)} | Current balance: ${money(d.balance)}</p><div class="form-grid"><div class="field"><label>Event date</label><input name="event_date" type="date" value="${d.event_date}"></div><div class="field"><label>Event time</label><input name="event_time" type="time" value="${d.event_time}"></div><div class="field"><label>Total (Rs.)</label><input name="total" type="number" min="${d.advance}" value="${d.total}"></div><div class="field"><label>Status</label><select name="status"><option ${d.status==="Upcoming"?"selected":""}>Upcoming</option><option ${d.status==="Completed"?"selected":""}>Completed</option><option ${d.status==="Cancelled"?"selected":""}>Cancelled</option></select></div><div class="field full-row"><label>Venue</label><input name="venue" value="${esc(d.venue)}"></div><div class="field"><label>Receive payment (Rs.)</label><input name="amount" type="number" min="0" max="${d.balance}" step="0.01" value="0"></div><div class="field"><label>Payment method</label><select name="method"><option>Cash</option><option>Bank Transfer</option><option>Card</option><option>Online</option></select></div><div class="field full-row"><label>Payment reference</label><input name="reference"></div></div><hr><b>Payment history</b>${d.payments.map(x=>`<p>${money(x.amount)} · ${esc(x.method)} · ${new Date(x.paid_at).toLocaleString()}</p>`).join("")||"<p>No additional payments recorded.</p>"}`,async w=>{await api(`/bookings/${d.id}`,{method:"PUT",body:JSON.stringify({customer_id:d.customer_id,event_name:d.event_name,event_date:w.querySelector('[name="event_date"]').value,event_time:w.querySelector('[name="event_time"]').value,venue:w.querySelector('[name="venue"]').value,package_name:d.package_name,total:Number(w.querySelector('[name="total"]').value),status:w.querySelector('[name="status"]').value,notes:d.notes||""})});const amount=Number(w.querySelector('[name="amount"]').value);if(amount>0){await api(`/bookings/${d.id}/payments`,{method:"POST",body:JSON.stringify({amount,method:w.querySelector('[name="method"]').value,reference:w.querySelector('[name="reference"]').value})})}toast("Booking updated");loadPage("bookings")})});
 $("#newBooking").onclick=async()=>{const customers=await api("/customers"),products=await api("/products");modal("Create event booking",`<div class="form-grid"><div class="field full-row"><label>Customer</label><select name="customer_id">${customers.map(c=>`<option value="${c.id}">${esc(c.name)} (${esc(c.phone)})</option>`).join("")}</select></div><div class="field full-row"><label>Event name</label><input name="event_name" placeholder="Birthday celebration" required></div><div class="field"><label>Event date</label><input name="event_date" type="date" required value="${new Date().toISOString().slice(0,10)}"></div><div class="field"><label>Event time</label><input name="event_time" type="time" value="10:00"></div><div class="field"><label>Package</label><select name="package_name">${products.filter(x=>x.kind==="package").map(x=>`<option>${esc(x.name)}</option>`).join("")}</select></div><div class="field"><label>Total (Rs.)</label><input name="total" type="number" min="0" value="25000"></div><div class="field"><label>Advance (Rs.)</label><input name="advance" type="number" min="0" value="5000"></div><div class="field"><label>Venue</label><input name="venue"></div></div>`,async w=>{const v=n=>w.querySelector(`[name="${n}"]`).value;await api("/bookings",{method:"POST",body:JSON.stringify({customer_id:Number(v("customer_id")),event_name:v("event_name"),event_date:v("event_date"),event_time:v("event_time"),package_name:v("package_name"),total:Number(v("total")),advance:Number(v("advance")),venue:v("venue")})});toast("Booking created");loadPage("bookings")})};
}
async function inventoryPage(p){
 const rows=await api("/inventory");
 p.innerHTML=heading("Inventory","Monitor stock levels and prevent shortages.")+`<div class="cards">${stat("Tracked items",rows.length,"◇","lav")}${stat("Low stock",rows.filter(x=>x.status==="Low Stock").length,"!","peach")}${stat("Total units",rows.reduce((a,x)=>a+x.stock,0),"▦","mint")}${stat("Inventory value",money(rows.reduce((a,x)=>a+x.stock*x.price,0)),"Rs","sky")}</div>`+
 table(["Item","Stock","Minimum level","Unit price","Status","Action"],rows.map(x=>`<tr><td><b>${esc(x.name)}</b></td><td>${x.stock}</td><td>${x.min_stock}</td><td>${money(x.price)}</td><td><span class="badge ${x.status==="Low Stock"?"warn":""}">${x.status}</span></td><td><button class="btn" data-adjust="${x.id}">＋ Add stock</button></td></tr>`));
 p.querySelectorAll("[data-adjust]").forEach(b=>b.onclick=()=>modal("Add stock",`<div class="field"><label>Quantity to add</label><input name="qty" type="number" min="1" value="1"></div>`,async w=>{const qty=Number(w.querySelector("[name=qty]").value);await api(`/inventory/${b.dataset.adjust}/adjust?quantity=${qty}&reason=Stock%20received`,{method:"POST"});toast("Stock updated");loadPage("inventory")}));
}
async function customersPage(p){
 const rows=await api("/customers");
 p.innerHTML=heading("Customers","Manage your customer contacts.",'<button class="btn primary" id="addCustomer">＋ Add Customer</button>')+
 table(["Customer","Phone","Email"],rows.map(x=>`<tr><td><b>${esc(x.name)}</b></td><td>${esc(x.phone)}</td><td>${esc(x.email)}</td></tr>`));
 $("#addCustomer").onclick=()=>modal("Add customer",`<div class="form-grid"><div class="field full-row"><label>Name</label><input name="name" required></div><div class="field"><label>Phone</label><input name="phone"></div><div class="field"><label>Email</label><input name="email" type="email"></div></div>`,async w=>{const v=n=>w.querySelector(`[name="${n}"]`).value;await api("/customers",{method:"POST",body:JSON.stringify({name:v("name"),phone:v("phone"),email:v("email")})});toast("Customer added");loadPage("customers")});
}
async function reportsPage(p){
 const d=await api("/reports"),sales=await api("/sales");
 p.innerHTML=heading("Reports","Business performance and transaction summary.",'<a class="btn primary" href="/api/reports/export.csv" id="exportCsv">Export sales CSV</a>')+
 `<div class="report-cards">${[['Total sales',money(d.total_sales)],['Completed sales',d.sales_count],['Event bookings',d.bookings_count],['Outstanding balances',money(d.outstanding_balance)]].map(x=>`<div class="report-box"><span class="muted">${x[0]}</span><strong>${x[1]}</strong></div>`).join("")}</div><div class="panel" style="margin-top:18px"><h3>Recent sales</h3>${table(["Invoice","Customer","Date","Payment","Total","Action"],sales.map(x=>`<tr><td><b>${x.invoice_number}</b></td><td>${esc(x.customer_name)}</td><td>${new Date(x.created_at).toLocaleString()}</td><td>${x.payment_method}</td><td><b>${money(x.total)}</b></td><td><button class="btn" data-invoice="${x.id}">Print</button></td></tr>`))}</div>`;
 $("#exportCsv").onclick=async e=>{e.preventDefault();try{const response=await fetch(API_BASE+"/api/reports/export.csv",{headers:{Authorization:"Bearer "+state.token}});if(!response.ok)throw new Error("CSV export failed");const blob=await response.blob(),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="partydecor-sales.csv";a.click();URL.revokeObjectURL(url)}catch(err){toast(err.message)}};
 p.querySelectorAll("[data-invoice]").forEach(b=>b.onclick=async()=>{const d=await api(`/sales/${b.dataset.invoice}`);const w=window.open("","_blank","width=420,height=700");if(!w){toast("Allow pop-ups to print invoices");return}w.document.write(`<html><head><title>${esc(d.invoice_number)}</title><style>body{font:14px Arial;padding:24px}h2{text-align:center}table{width:100%;border-collapse:collapse}td,th{padding:7px;border-bottom:1px solid #ddd;text-align:left}.right{text-align:right}</style></head><body><h2>${esc(d.store)}</h2><p>${esc(d.address)}<br>${esc(d.phone)}</p><hr><b>Invoice ${esc(d.invoice_number)}</b><p>${new Date(d.created_at).toLocaleString()}<br>Customer: ${esc(d.customer_name)}</p><table><tr><th>Item</th><th>Qty</th><th class="right">Amount</th></tr>${d.items.map(i=>`<tr><td>${esc(i.name)}</td><td>${i.quantity}</td><td class="right">${money(i.line_total)}</td></tr>`).join("")}</table><p>Subtotal: ${money(d.subtotal)}<br>Discount: ${money(d.discount)}<br><b>Total: ${money(d.total)}</b></p><p>${esc(d.footer)}</p><script>window.onload=()=>window.print()<\/script></body></html>`);w.document.close()});
}
async function settingsPage(p){
 const d=await api("/settings");
 p.innerHTML=heading("Settings","Store profile, staff accounts and system activity.")+`<div class="settings-grid"><div class="panel"><h3>Store profile</h3><div class="form-grid"><div class="field full-row"><label>Business name</label><input id="setName" value="${esc(d.business_name)}"></div><div class="field"><label>Phone</label><input id="setPhone" value="${esc(d.phone)}"></div><div class="field"><label>Email</label><input id="setEmail" value="${esc(d.email)}"></div><div class="field full-row"><label>Address</label><input id="setAddress" value="${esc(d.address)}"></div><div class="field"><label>Currency</label><select id="setCurrency"><option ${d.currency==="LKR"?"selected":""}>LKR</option><option ${d.currency==="USD"?"selected":""}>USD</option></select></div><div class="field full-row"><label>Invoice footer</label><input id="setFooter" value="${esc(d.invoice_footer)}"></div></div><button class="btn primary" id="saveSettings">Save store profile</button></div><div class="panel"><h3>Staff accounts</h3><div id="staffList">Loading…</div><button class="btn primary" id="addStaff">＋ Add staff member</button></div><div class="panel"><h3>Audit log</h3><div id="auditList">Loading…</div></div><div class="panel"><h3>Account</h3><p>Signed in to your business workspace.</p><button class="btn danger" id="signout">Sign out</button></div></div>`;
 $("#saveSettings").onclick=async()=>{try{await api("/settings",{method:"PUT",body:JSON.stringify({business_name:$("#setName").value,phone:$("#setPhone").value,email:$("#setEmail").value,address:$("#setAddress").value,currency:$("#setCurrency").value,invoice_footer:$("#setFooter").value})});$("#storeName").textContent=$("#setName").value;toast("Store profile saved")}catch(e){toast(e.message)}};
 $("#addStaff").onclick=()=>modal("Add staff account",`<div class="form-grid"><div class="field full-row"><label>Name</label><input name="name" required></div><div class="field full-row"><label>Email</label><input name="email" type="email" required></div><div class="field full-row"><label>Password (minimum 12 characters)</label><input name="password" type="password" minlength="12" required></div><div class="field"><label>Role</label><select name="role"><option value="cashier">Cashier</option><option value="manager">Manager</option></select></div></div>`,async w=>{const v=n=>w.querySelector(`[name="${n}"]`).value;await api("/users",{method:"POST",body:JSON.stringify({name:v("name"),email:v("email"),password:v("password"),role:v("role")})});toast("Staff account created");loadPage("settings")});
 try{const users=await api("/users");$("#staffList").innerHTML=table(["Name","Email","Role"],users.map(x=>`<tr><td>${esc(x.name)}</td><td>${esc(x.email)}</td><td>${esc(x.role)}</td></tr>`))}catch(e){$("#staffList").textContent=e.message}
 try{const logs=await api("/audit");$("#auditList").innerHTML=logs.slice(0,8).map(x=>`<p class="muted">${esc(x.action)} ${esc(x.entity)} · ${new Date(x.created_at).toLocaleString()}</p>`).join("")||"No activity yet"}catch(e){$("#auditList").textContent=e.message}
 $("#signout").onclick=()=>$("#logoutBtn").click();
}
async function suppliersPage(p){
 const rows=await api("/suppliers");
 p.innerHTML=heading("Suppliers","Manage decoration material and product suppliers.",'<button class="btn primary" id="addSupplier">＋ Add Supplier</button>')+table(["Supplier","Phone","Email","Address"],rows.map(x=>`<tr><td><b>${esc(x.name)}</b></td><td>${esc(x.phone)}</td><td>${esc(x.email)}</td><td>${esc(x.address)}</td></tr>`));
 $("#addSupplier").onclick=()=>modal("Add supplier",`<div class="form-grid"><div class="field full-row"><label>Supplier name</label><input name="name" required></div><div class="field"><label>Phone</label><input name="phone"></div><div class="field"><label>Email</label><input name="email" type="email"></div><div class="field full-row"><label>Address</label><input name="address"></div></div>`,async w=>{const v=n=>w.querySelector(`[name="${n}"]`).value;await api("/suppliers",{method:"POST",body:JSON.stringify({name:v("name"),phone:v("phone"),email:v("email"),address:v("address")})});toast("Supplier added");loadPage("suppliers")});
}
async function purchasesPage(p){
 const [rows,products,suppliers]=await Promise.all([api("/purchases"),api("/products"),api("/suppliers")]);
 p.innerHTML=heading("Purchases","Record stock purchases. Saving a purchase automatically increases inventory.",'<button class="btn primary" id="newPurchase">＋ Record Purchase</button>')+table(["Reference","Supplier","Date","Total"],rows.map(x=>`<tr><td><b>${esc(x.reference||("PUR-"+x.id))}</b></td><td>${esc(x.supplier)}</td><td>${new Date(x.created_at).toLocaleString()}</td><td>${money(x.total)}</td></tr>`));
 $("#newPurchase").onclick=()=>modal("Record stock purchase",`<div class="form-grid"><div class="field"><label>Supplier</label><select name="supplier_id"><option value="">— None —</option>${suppliers.map(x=>`<option value="${x.id}">${esc(x.name)}</option>`).join("")}</select></div><div class="field"><label>Reference</label><input name="reference" placeholder="Invoice / GRN"></div><div class="field full-row"><label>Stock item</label><select name="product_id">${products.filter(x=>x.kind==="product").map(x=>`<option value="${x.id}">${esc(x.name)} (current: ${x.stock})</option>`).join("")}</select></div><div class="field"><label>Quantity</label><input name="quantity" type="number" min="1" value="1"></div><div class="field"><label>Unit cost (Rs.)</label><input name="unit_cost" type="number" min="0" step="0.01" value="0"></div><div class="field full-row"><label>Note</label><input name="note"></div></div>`,async w=>{const v=n=>w.querySelector(`[name="${n}"]`).value;await api("/purchases",{method:"POST",body:JSON.stringify({supplier_id:v("supplier_id")?Number(v("supplier_id")):null,reference:v("reference"),note:v("note"),items:[{product_id:Number(v("product_id")),quantity:Number(v("quantity")),unit_cost:Number(v("unit_cost"))}]})});toast("Purchase saved and stock increased");loadPage("purchases")});
}
function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
(async()=>{if(state.token){try{const me=await api("/me");$("#storeName").textContent=me.tenant;showApp();await loadPage("dashboard")}catch{state.token=null;localStorage.removeItem("pd_token");showLogin()}}else showLogin()})();
