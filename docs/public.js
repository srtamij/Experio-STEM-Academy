'use strict';
const $=s=>document.querySelector(s);
const menu=$('.menu'),nav=$('#navlinks');
menu.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));});
nav.addEventListener('click',e=>{if(e.target.closest('a')){nav.classList.remove('open');menu.setAttribute('aria-expanded','false');}});
const grades=window.CURRICULUM||[];
const label=g=>/^[0-9]+$/.test(g)?'Grade '+g:g;
function elem(tag,txt,cls){const e=document.createElement(tag);e.textContent=txt;if(cls)e.className=cls;return e;}
function showGrade(g){$('#grades').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.grade===g.grade)));const panel=$('#grade-detail');panel.replaceChildren(elem('span',label(g.grade),'tag'),elem('h3',g.title),elem('p',g.lessons.length+' interactive lessons • '+g.projects.length+' linked practical projects'));const ul=document.createElement('ul');g.lessons.forEach(l=>ul.append(elem('li',l.title)));const link=elem('a','Open '+label(g.grade)+' curriculum →','btn');link.href='./academy.html?grade='+encodeURIComponent(g.grade)+'#curriculum';panel.append(ul,link);}
grades.forEach(g=>{const b=elem('button',label(g.grade));b.type='button';b.dataset.grade=g.grade;b.setAttribute('aria-pressed','false');b.addEventListener('click',()=>showGrade(g));$('#grades').append(b);});if(grades.length)showGrade(grades[0]);
document.querySelectorAll('.kit-request').forEach(b=>b.addEventListener('click',()=>{$('#interest').value=b.dataset.kit;location.hash='enquiry';$('#enquiry-form input').focus({preventScroll:true});}));
const form=$('#enquiry-form'),status=$('#form-status');
function enquiry(){const d=new FormData(form);return ['Experio STEM Academy – Enquiry','Adult contact: '+d.get('name'),'Organisation: '+(d.get('school')||'Not specified'),'Contact email: '+d.get('email'),'Interest: '+d.get('interest'),'Requirements: '+(d.get('details')||'Not specified'),'','Prepared locally; not submitted.'].join('\n');}
form.addEventListener('submit',e=>{e.preventDefault();const url=URL.createObjectURL(new Blob([enquiry()],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='Experio_Enquiry.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status.textContent='Enquiry file prepared. Share it with your Experio contact; it has not been sent.';});
$('#copy-enquiry').addEventListener('click',async()=>{if(!form.reportValidity())return;try{await navigator.clipboard.writeText(enquiry());status.textContent='Enquiry copied. It has not been sent.';}catch{status.textContent='Clipboard unavailable. Use Download enquiry instead.';}});
