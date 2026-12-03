// Run with 32-bit cscript. Read-only checks; no database or workbook is changed.
var fso = new ActiveXObject('Scripting.FileSystemObject');
var root = fso.GetAbsolutePathName(WScript.Arguments.Item(0));
var failures = 0;
function checkFile(path) {
  var ok = fso.FileExists(path);
  WScript.Echo((ok ? 'OK: ' : 'MISSING: ') + path);
  if (!ok) failures++;
}
function checkCom(name, required) {
  try { var obj = new ActiveXObject(name); WScript.Echo('OK: ' + name); return obj; }
  catch (e) { WScript.Echo((required ? 'ERROR: ' : 'OPTIONAL: ') + name + ' - ' + (e.description || e.message)); if (required) failures++; return null; }
}
var core = fso.BuildPath(root, 'core');
var names = ['config.js', 'storage.js', 'report.js', 'report-ui.js'];
for (var i = 0; i < names.length; i++) checkFile(fso.BuildPath(core, names[i]));
checkFile(fso.BuildPath(root, 'configs\\config.json'));
checkFile(fso.BuildPath(root, 'configs\\database.json'));
checkFile(fso.BuildPath(root, 'templates\\empty.sqlite'));
if (fso.FileExists(fso.BuildPath(root, 'tools\\Journal.cmd'))) checkFile(fso.BuildPath(root, 'templates\\\u0416\u0443\u0440\u043d\u0430\u043b.xls'));
if (fso.FileExists(fso.BuildPath(root, 'tools\\Reports.cmd'))) checkFile(fso.BuildPath(root, 'templates\\\u041e\u0442\u0447\u0451\u0442\u044b.xls'));
checkCom('ADODB.Connection', true);
checkCom('ADODB.Stream', true);
var excel = checkCom('Excel.Application', false);
if (excel) excel.Quit();
WScript.Echo('Required checks failed: ' + failures + '. ODBC driver, DSN and database connection must be tested separately.');
WScript.Quit(failures ? 1 : 0);
