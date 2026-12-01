// Máscaras de formatação
function digitos(v){return v.replace(/\D/g,"");}
const mascaras={
  cpf(v){const d=digitos(v).slice(0,11);let o=d.slice(0,3);
    if(d.length>3)o+="."+d.slice(3,6);if(d.length>6)o+="."+d.slice(6,9);if(d.length>9)o+="-"+d.slice(9);return o;},
  telefone(v){const d=digitos(v).slice(0,11);if(!d)return"";const c=d.length>10?7:6;let o="("+d.slice(0,2);
    if(d.length>2)o+=") "+d.slice(2,c);if(d.length>c)o+="-"+d.slice(c);return o;}
};
document.querySelectorAll("[data-mask]").forEach(i=>{
  const aplicar=()=>{i.value=mascaras[i.dataset.mask](i.value);};
  aplicar();i.addEventListener("input",aplicar);
});
// Validação de CPF (dígitos verificadores)
function cpfOk(cpf){const c=digitos(cpf);if(c.length!==11||/^(\d)\1{10}$/.test(c))return false;
  for(const n of [9,10]){let s=0;for(let i=0;i<n;i++)s+=+c[i]*(n+1-i);if((s*10%11)%10!==+c[n])return false;}return true;}
// Validação no front-end (o back-end valida tudo de novo)
document.querySelectorAll("form[novalidate]").forEach(f=>f.addEventListener("submit",e=>{
  const erros=[];
  f.querySelectorAll("input,select").forEach(i=>{
    if(i.required&&!i.value.trim())erros.push((i.dataset.label||i.name)+" é obrigatório.");});
  const val=n=>{const el=f.querySelector(`[name=${n}]`);return el&&el.value.trim()?el.value.trim():null;};
  if(val("cpf")&&!cpfOk(val("cpf")))erros.push("CPF inválido.");
  if(val("email")&&!/^[\w.+-]+@[\w-]+(\.[\w-]+)+$/.test(val("email")))erros.push("E-mail inválido.");
  if(val("telefone")&&!/^\d{10,11}$/.test(digitos(val("telefone"))))erros.push("Telefone inválido.");
  const s=f.querySelector("[data-forte]");
  if(s&&s.value&&!/^(?=.*[a-z])(?=.*[A-Z])(?=.*[\d\W_]).{8,}$/.test(s.value))
    erros.push("Senha fraca: mínimo 8 caracteres, com maiúscula, minúscula e número/símbolo.");
  if(erros.length){e.preventDefault();const b=document.getElementById("erros");b.textContent=erros.join(" • ");b.hidden=false;}
}));
// Busca rápida nas listas
const busca=document.querySelector(".busca");
if(busca)busca.addEventListener("input",()=>{const q=busca.value.toLowerCase();
  document.querySelectorAll("tbody tr").forEach(tr=>{tr.hidden=!tr.textContent.toLowerCase().includes(q);});});
