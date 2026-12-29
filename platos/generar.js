// Dibuja las imágenes de los platos: node platos/generar.js [id ...]
// Sin ids las rehace todas, también las que hayas cambiado por una foto.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{
  const b=await chromium.launch(),p=await b.newPage({viewport:{width:560,height:560}});
  await p.setContent('<body style="margin:0;background:none"><div id="x"></div>');
  for(const f of['../recetas.js','dibujos.js'])await p.addScriptTag({path:path.join(__dirname,f)});
  const pide=process.argv.slice(2),ids=(await p.evaluate(()=>['vacio',...RECETAS.map(r=>r.id)])).filter(i=>!pide.length||pide.includes(i));
  for(const id of ids){
    await p.evaluate(id=>{document.querySelector('#x').innerHTML=plato(RECETAS.find(r=>r.id===id)?.pl)},id);
    const png=(await p.screenshot({omitBackground:true})).toString('base64');
    const webp=await p.evaluate(async s=>{const i=new Image;i.src='data:image/png;base64,'+s;await i.decode();const c=document.createElement('canvas');c.width=c.height=560;c.getContext('2d').drawImage(i,0,0);return c.toDataURL('image/webp',.86).split(',')[1]},png);
    fs.writeFileSync(path.join(__dirname,id+'.webp'),Buffer.from(webp,'base64'));
  }
  await b.close();
})();
