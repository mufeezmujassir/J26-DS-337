// Offline exporter. The Flutter app depends only on generated Dart and native assets.
const fs=require('node:fs'),path=require('node:path'),cheerio=require('cheerio')
const project=path.resolve(__dirname,'../..')
const root=path.resolve(project,'../stitch_wandaraya_travel_design_system')
const read=file=>fs.readFileSync(file,'utf8')
function write(file,data){
 const target=path.join(project,file)
 fs.mkdirSync(path.dirname(target),{recursive:true})
 fs.writeFileSync(target,data)
}
const {actions,tabs,stages,admin}=require('./routes')
const landscape=require('./scenery')
const config=read(path.join(root,'a01_splash/code.html'))
function tokens(key){
 const data=config.split('      '+key+': {')[1].split('\n      },')[0]
 return JSON.parse(('{'+data+'}').replace(/\/\/[^\n]*/g,'').replace(/'([^']*)'/g,(_,v)=>JSON.stringify(v)).replace(/([{,]\s*)(\w+):/g,'$1"$2":').replace(/,\s*}/g,'}'))
}
const colors={...tokens('colors'),white:'#ffffff',black:'#000000'}
const sizes=tokens('spacing'),radius=tokens('borderRadius'),type=tokens('fontSize')
delete radius.DEFAULT; const camel=s=>s.replace(/-(.)/g,(_,v)=>v.toUpperCase())
const q=s=>JSON.stringify(s).replace(/\$/g,'\\$')
const header="// Generated from Stitch by tool/stitch/native.cjs.\n"
const material="import 'package:material_ui/material_ui.dart';\n"
const pkg="package:wandaraya_frontend/"
function constants(name,data,format){
 return 'abstract final class '+name+' {\n'+Object.entries(data).map(([k,v])=>'static const '+camel(k==='2xl'?'xxl':k)+'='+format(v)+';').join('\n')+'\n}\n'
}
write('lib/core/theme/app_colors.dart',header+material+constants('AppColors',colors,v=>'Color(0xff'+v.slice(1)+')'))
write('lib/core/theme/tokens.dart',header+material+constants('Space',sizes,v=>parseFloat(v)+'.0')+constants('Corners',radius,v=>parseFloat(v)+'.0')+constants('TypeScale',type,([size,o])=>'TextStyle(fontSize:'+parseFloat(size)+',height:'+parseFloat(o.lineHeight)/parseFloat(size)+',letterSpacing:'+parseFloat(o.letterSpacing)+',fontWeight:FontWeight.w'+o.fontWeight+')'))
function unit(v){
 if(sizes[v])return 'Space.'+camel(v==='2xl'?'xxl':v)
 if(/^\d+(\.\d+)?$/.test(v))return Number(v)*4
 if(/^\[\d+px\]$/.test(v))return parseInt(v.slice(1))
}
function color(value){
 if(!value)return
 const [name,alpha]=value.split('/')
 if(!colors[name])return
 return alpha?'Color(0x'+Math.round(alpha*2.55).toString(16).padStart(2,'0')+colors[name].slice(1)+')':'AppColors.'+camel(name)
}
function edges(cls,prefix){
 let a=[0,0,0,0]
 for(let c of cls){
 const m=c.match(new RegExp('^'+prefix+'([trblxy]?)-(.+)$'))
 if(!m||unit(m[2])==null)continue
 a=a.map((v,i)=>['lx','ty','rx','by'][i].includes(m[1])?unit(m[2]):v)
 }
 if(a.some(Boolean))return a.every(x=>x===a[0])?'EdgeInsets.all('+a[0]+')':'EdgeInsets.fromLTRB('+a+')'
}
function feature(id){
 if(id[0]==='i')return 'admin'
 return 'features/'+({a:'auth',b:'onboarding',c:'discovery',j:'ready_made_trips',l:'sharing',h:id==='h04'?'notifications':id==='h05'?'profile':/^h(0[7-9]|1[0-4])/.test(id)?'settings':'trips',k:/^k0[1-7]|k37/.test(id)?'chats':'trip_planning'})[id[0]]
}
const imports=[],pages=[]
for(const name of fs.readdirSync(root).filter(x=>/^[a-z]\d\d_/.test(x))){
 const id=name.slice(0,3)+(name.endsWith('_desktop')?'d':name.endsWith('_tablet')?'t':'')
 const $=cheerio.load(read(path.join(root,name,'code.html')))
 const controls=$('button,a').filter((_,el)=>!$(el).closest('nav').length).get()
 const targets=actions[id]?.split(' ')||[]
 const groupIds=new Map()
 function render(el,top=false){
 if(el.type==='text')return 'TravelText('+q(el.data.trim().replace(/\s+/g,' '))+')'
 const node=$(el),attr=el.attribs,tag=el.name,cls=(attr.class||'').split(/\s+/),has=c=>cls.includes(c)
 const val=key=>cls.find(c=>c.startsWith(key+'-'))?.slice(key.length+1)
 const label=node.text().trim().replace(/\s+/g,' ')
 const args=[]
 function set(k,v){if(v!=null&&v!==false)args.push(k+':'+v)}
 if(has('material-symbols-outlined')){
 const size=parseFloat(val('text')?.slice(1))||24
 return 'TravelIcon('+q(label)+',size:'+size+(color(cls.find(c=>c.startsWith('text-')&&color(c.slice(5)))?.slice(5))?',color:'+color(cls.find(c=>c.startsWith('text-')&&color(c.slice(5))).slice(5)):'')+(attr.style?.includes('FILL')?',filled:true':'')+')'
 }
 if(tag==='svg'){
 write('assets/images/'+id+'.svg',$.html(el))
 return 'TravelImage("images/'+id+'.svg",height:180)'
 }
 if(tag==='img'){
 let file='brand/logo.png'
 if(!/wandaraya/i.test(attr.alt)){
 if(/hill country|tea country|highlands|tea hills/i.test(attr.alt))file='images/onboarding_tea_country.png'
 else{
 file='images/'+(/galle|fort/i.test(attr.alt)?'fort':/coast|bay|beach/i.test(attr.alt)?'coast':/kandy|temple/i.test(attr.alt)?'kandy':'bridge')+'.svg'
 write('assets/'+file,landscape(attr.alt))
 }}
 const parentHeight=node.parent().attr('class')?.match(/\bh-(\d+)\b/)?.[1]
 set('width',unit(val('w')));set('height',unit(val('h'))??(has('h-full')&&has('object-cover')?unit(parentHeight):null));set('label',q(attr.alt));set('pulse',id==='a01')
 return 'TravelImage('+q(file)+','+args+')'
 }
 if(tag==='table')return 'TravelTable(['+node.find('tr').get().map(tr=>'['+$(tr).children().get().map(c=>render(c))+']')+'])'
 if(tag==='select')return 'TravelSelect(['+node.children().get().map(c=>q($(c).text()))+'])'
 if(tag==='details')return 'Material(color:AppColors.surface,child:ExpansionTile(title:'+render(node.children().first()[0])+',children:['+node.children().get().slice(1).map(c=>render(c))+']))'
 if(['input','textarea'].includes(tag)){
 set('kind',q(attr.type||tag));set('hint',q(attr.placeholder||''));set('initial',q(attr.type==='password'?'':attr.value||label));set('checked',attr.checked!=null)
 set('composer',!!node.closest('footer').length&&targets.includes('send'))
 return 'TravelField('+args+')'
 }
 const iconField=!!node.children('input').length&&!!node.children('.absolute').length
 if(tag==='nav'&&attr['aria-label']==='Primary'&&has('grid-cols-5')&&Object.values(tabs).includes(id))return 'TravelTabs('+q(id)+')'
 let kids=node.contents().get().filter(c=>c.type==='tag'||c.type==='text'&&c.data.trim())
 const row=(has('flex')||has('inline-flex'))&&!has('flex-col')||iconField
 const grid=Number(val('grid-cols'))
 const rail=has('overflow-x-auto')&&row
 let action
 const index=controls.indexOf(el)
 if(index>=0)action=id==='c05'&&index>0?'c02':targets[index]||'preview'
 else if(tag==='a'||tag==='button')action=Object.entries(id.startsWith('i')?admin:tabs).find(([k])=>label.toLowerCase().includes(k.toLowerCase()))?.[1]||'directory'
 if(tag==='article')action=({c01:node.find('button').length?'h02':'c09',c02:'c09',c08:'c09',j01:'j07',l01:'l02',k20:'k22'})[id]
 if(tag==='span'&&node.closest('header').length&&/^\d\./.test(label))action=Object.entries(stages).find(([k])=>label.includes(k))?.[1]
 if(action==='preview'&&id==='c05')action='back'
 if(has('absolute')&&!iconField&&!node.siblings('input').length)set('overlay',has('bottom-md')?'Alignment.bottomRight':has('left-md')?'Alignment.topLeft':'Alignment.topRight')
 if(top)set('viewport',true)
 if(rail)set('rail',true)
 else if(has('flex-wrap'))set('wrap',true)
 else if(row)set('horizontal',true)
 if(grid)set('columns',grid)
 set('gap',unit(val('gap')||val('space-y')||val('space-x')))
 const plainButton=tag==='button'&&!has('text-left')&&!row&&!has('flex-col')
 set('center',has('items-center')||has('text-center')||plainButton||iconField)
 set('middle',has('justify-center')||plainButton)
 set('between',has('justify-between'))
 set('end',has('justify-end')||has('self-end')||has('text-right'))
 set('stretch',has('w-full')||has('flex-1')||['div','main','header','footer','article','section','nav','form','label','ul','aside'].includes(tag)&&!node.parent().is('.flex:not(.flex-col),.inline-flex')&&!val('w')&&!has('self-end')&&!has('self-start'))
 set('width',unit(val('w')))
 if(/^\d\/\d$/.test(val('w')))set('fraction',val('w'))
 if(/^\[\d+%\]$/.test(val('w')))set('fraction',parseInt(val('w').slice(1))/100)
 set('minHeight',has('h-full')&&!kids.length?6:unit(val('h'))??(!attr['data-stitch-vh']?unit(val('min-h')):null))
 set('padding',edges(cls,'p'));set('margin',edges(cls,'m'))
 const bg=color(val('bg'))
 set('background',bg)
 const side=has('border-2')?'border':cls.find(c=>/^border(-[tblr])?$/.test(c))
 if(side){set('border',color(cls.find(c=>c.startsWith('border-')&&color(c.slice(7)))?.slice(7))||'AppColors.border');if(side.length>6)set('side',q(side.at(-1)))}
 const r=val('rounded')||(has('rounded')?'md':null)
 if(radius[r])set('radius','Corners.'+r)
 set('shadow',!!val('shadow'))
 const font=attr['data-design-text-token']||cls.find(c=>c.startsWith('text-')&&type[c.slice(5)])?.slice(5)
 const fg=color(cls.find(c=>c.startsWith('text-')&&color(c.slice(5)))?.slice(5))
 if(type[font])set('style','TypeScale.'+camel(font))
 set('ink',fg);set('heading',has('font-headline')||has('font-display')||/^h\d$/.test(tag))
 const weight={medium:500,semibold:600,bold:700,extrabold:800}[cls.find(c=>/^font-(medium|semibold|bold|extrabold)$/.test(c))?.slice(5)]
 if(weight)set('weight','FontWeight.w'+weight)
 if(iconField){set('padding','EdgeInsets.symmetric(horizontal:12)');set('gap',8);set('background','AppColors.surface');set('border','AppColors.border');set('radius','Corners.md')}
 if(row&&!rail&&!has('flex-wrap')){
 const flex=kids.map(c=>{
 const s=c.attribs?.class||''
 if((c.name==='img'&&s.includes('w-full'))||(c.name==='input'&&!['checkbox','radio'].includes(c.attribs.type)))return 2; if(/material-symbols|(^| )w-(\d+|touch-target)\b/.test(s)||c.name==='img'||['checkbox','radio'].includes(c.attribs?.type))return 0
 if(/\bflex-1\b|min-w-0|w-full/.test(s)||c.name==='input')return 2
 return 1
 })
 if(kids.some(c=>c.name==='nav')&&id.length===4)kids.forEach((c,i)=>flex[i]=c.name==='nav'?2:0)
 if(flex.includes(2))flex.forEach((v,i)=>{if(v===1)flex[i]=0})
 set('flex','['+flex+']')
 }
 if(grid===12)set('spans','['+kids.map(c=>Number(c.attribs?.class?.match(/col-span-(\d+)/)?.[1])||12)+']')
 if(tag==='main'&&targets.includes('send'))set('messages',true)
 if(tag==='article')set('article',true)
 const children=tag==='p'&&kids.length>1&&kids.every(c=>c.type==='text'||['span','strong'].includes(c.name)&&!$(c).hasClass('material-symbols-outlined'))?
 ['Text.rich(TextSpan(children:['+kids.map(c=>c.type==='text'?'TextSpan(text:'+q(c.data.replace(/\s+/g,' '))+')':'TextSpan(text:'+q($(c).text())+',style:TextStyle(fontWeight:FontWeight.w600,color:AppColors.primary))')+']))']:kids.map(c=>render(c))
 let result='TravelPanel('+[...new Map(args.map(s=>[s.split(':')[0],s])).values(),'children:['+children+']'].join(',')+')'
 if(action){
 if(!groupIds.has(el.parent))groupIds.set(el.parent,groupIds.size)
 result='TravelButton('+q(action)+',control:'+index+',group:'+groupIds.get(el.parent)+(attr['aria-label']?',label:'+q(attr['aria-label']):'')+(['AppColors.primary','AppColors.softAccent','AppColors.aiAccent'].includes(bg)||attr['aria-checked']==='true'?',selected:true':'')+',child:'+result+')'
 }
 return result
 }
 const main=$('body').children().first()
 const foot=main.children('footer.sticky,nav.sticky').last().remove()
 const head=main.children('header.sticky').first().remove()
 const screen=name.split('_').map(w=>w[0].toUpperCase()+w.slice(1)).join('')+'Screen'
 const file=feature(id)+'/presentation/'+name+'_screen.dart'
 const body=render(main[0],true)
 const slots=(head.length?',header:'+render(head[0]):'')+(foot.length?',footer:'+render(foot[0]):'')
 write('lib/'+file,header+"import '"+pkg+"design_system/travel.dart';\nclass "+screen+" extends StatelessWidget {const "+screen+"({super.key}); @override Widget build(BuildContext context)=>const TravelPage("+q(id)+",body:"+body+slots+");}\n")
 imports.push("import '"+pkg+file+"';")
 pages.push(q(id)+': ('+q($('title').text().split(' —')[0])+','+screen+'())')
}
write('lib/core/routing/screens.dart',header+material+imports.join('\n')+'\nconst screens=<String,(String,Widget)>{'+pages+'};')
console.log(pages.length+' Flutter screens exported')




