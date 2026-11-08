// Usa el menú visible; verifica que el cambio también alcance el formulario.
async function selectValue(control,value){
 const label=await control.evaluate((el,key)=>Array.from(el.previousElementSibling.options).find(option=>option.value===String(key))?.textContent,value);
 if(label===undefined)throw new Error('Opción inexistente en el selector');
 await control.click();await control.page().locator('.select-popover').getByRole('option',{name:label,exact:true}).click();
}
async function selectedValue(control){return control.evaluate(el=>el.previousElementSibling.value)}
module.exports={selectValue,selectedValue};
