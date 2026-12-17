"""Generate as-built UML class/state/sequence diagrams using Graphviz."""
from pathlib import Path
import ast, subprocess, html
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'diagrams'
parts={}
for file in ('model','navigation','services','scenario','engine'):
    for c in ast.parse((ROOT/'fleet'/f'{file}.py').read_text()).body:
        if isinstance(c, ast.ClassDef) and c.name!='ScenarioError':
            attrs=[]; methods=[]
            for n in c.body:
                if isinstance(n,ast.AnnAssign): attrs.append('+ '+ast.unparse(n.target)+': '+ast.unparse(n.annotation))
                if isinstance(n,ast.Assign):
                    for t in n.targets:
                        if isinstance(t,ast.Name):
                            val=ast.unparse(n.value)
                            attrs.append(('+ '+t.id+': property') if val.startswith('property(') else '+ '+t.id+' [class]')
                if isinstance(n,ast.FunctionDef):
                    if n.name=='__init__':
                        for a in ast.walk(n):
                            if isinstance(a,(ast.Assign,ast.AnnAssign)):
                                targets=a.targets if isinstance(a,ast.Assign) else [a.target]
                                for t in targets:
                                    if isinstance(t,ast.Attribute) and isinstance(t.value,ast.Name) and t.value.id=='self':
                                        name=t.attr
                                        if name not in [x[2:] for x in attrs]: attrs.append(('- ' if name.startswith('_') else '+ ')+name)
                    args=[a.arg for a in n.args.args if a.arg!='self']
                    if n.args.kwarg: args.append('**'+n.args.kwarg.arg)
                    prefix='# ' if n.name.startswith('_') and not n.name.startswith('__') else '+ '
                    methods.append(prefix+n.name+'('+', '.join(args)+')')
            parts[c.name]=(attrs,methods)
parts['ScenarioError']=([],[])
abstract={'Robot','IPathFinder','IAssignmentStrategy'}
def label(name):
    attrs,methods=parts[name]
    title=('«abstract»<BR/>' if name in abstract else '')+html.escape(name)+ ('&lt;T&gt;' if name in ('Registry','Fleet','OrderQueue') else '')
    def row(values):
        return '<TR><TD ALIGN="LEFT" BALIGN="LEFT">'+''.join((('<U>'+html.escape(v.replace(' [class]',''))+'</U>') if v.endswith(' [class]') else html.escape(v))+'<BR ALIGN="LEFT"/>' for v in values)+'</TD></TR>' if values else ''
    return f'<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="5" COLOR="#35566a"><TR><TD BGCOLOR="#dbeaf0"><B>{title}</B></TD></TR>{row(attrs)}{row(methods)}</TABLE>>'
edges=[
 ('PickerRobot','Robot','empty',''),('ForkliftRobot','Robot','empty',''),('DroneScanner','Robot','empty',''),('PersonalisedPicker','PickerRobot','empty',''),
 ('OrderQueue','Registry','empty',''),('Fleet','Registry','empty',''),('AStarPathFinder','IPathFinder','empty',''),('NearestSuitableStrategy','IAssignmentStrategy','empty',''),
 ('ScenarioError','ValueError','empty',''),('Robot','Position','vee','1 position'),('Robot','Order','vee','0..1 assigned'),
 ('Order','Position','vee','2 endpoints'),('Fleet','Robot','odiamond','0..*'),('OrderQueue','Order','odiamond','0..*'),
 ('Scenario','Grid','diamond','1'),('Scenario','Robot','odiamond','1..* templates'),('Scenario','Order','odiamond','0..*'),
 ('SimulationEngine','Fleet','diamond','1'),('SimulationEngine','OrderQueue','diamond','1'),('SimulationEngine','Scenario','vee','1'),
 ('SimulationEngine','AStarPathFinder','diamond','1'),('SimulationEngine','NearestSuitableStrategy','diamond','1'),
 ('SimulationEngine','OrderDispatcher','diamond','1'),('SimulationEngine','EventLogger','diamond','1'),('SimulationEngine','StatisticsCollector','diamond','1'),
 ('SimulationEngine','MovementCoordinator','vee','1 per tick'),('MovementCoordinator','ReservationTable','diamond','1'),
 ('MovementCoordinator','Grid','vee','1'),('ReservationTable','Robot','vee','reserves layer / position'),('OrderDispatcher','IAssignmentStrategy','vee','1'),
 ('NearestSuitableStrategy','IPathFinder','vee','1'),('NearestSuitableStrategy','Scenario','vee','1'),
 ('ScenarioLoader','Scenario','vee','creates'),('ScenarioLoader','ScenarioError','vee','raises'),('RobotFactory','Robot','vee','creates')]
def diagram(filename,names):
    body=['digraph UML {','graph [rankdir=TB, pad=0.15, nodesep=0.28, ranksep=0.58, bgcolor="white", splines=polyline];','node [shape=plain,fontname="Arial",fontsize=10]; edge [fontname="Arial",fontsize=8,color="#526b7a"];']
    for n in names:
        if n=='ValueError': body.append('ValueError [label="ValueError",shape=box];')
        else: body.append(f'{n} [label={label(n)}];')
    for a,b,arrow,txt in edges:
        if a not in names or b not in names: continue
        if arrow in ('diamond','odiamond'): body.append(f'{a} -> {b} [dir=both,arrowtail={arrow},arrowhead=none,label="{txt}"];')
        else: body.append(f'{a} -> {b} [arrowhead={arrow},label="{txt}"];')
    body.append('}')
    render(filename,'\n'.join(body))
def render(name,source):
    f=D/(name+'.dot');f.write_text(source)
    for fmt in ('svg','png','pdf'): subprocess.run(['dot',f'-T{fmt}','-Gdpi=160',str(f),'-o',str(D/(name+'.'+fmt))],check=True)
diagram('class_full',set(parts)|{'ValueError'})
diagram('class_domain',['Robot','PickerRobot','ForkliftRobot','DroneScanner','PersonalisedPicker','Position','Order','Grid','Scenario','Registry','Fleet','OrderQueue'])
diagram('class_services',['SimulationEngine','MovementCoordinator','ReservationTable','IPathFinder','AStarPathFinder','IAssignmentStrategy','NearestSuitableStrategy','OrderDispatcher','EventLogger','StatisticsCollector','ScenarioLoader','RobotFactory','ScenarioError','ValueError'])
render('state_machine', '''digraph G {
graph [rankdir=TB, bgcolor="white", pad=".2", nodesep=.45, ranksep=.6]; node [shape=box,style="rounded,filled",fillcolor="#e8f2f5",fontname="Arial"]; edge [fontname="Arial",fontsize=10,color="#385567"];
start [shape=circle,label="",width=.15,fillcolor="#17364a"]; start -> IDLE;
IDLE -> ASSIGNED [label="assign [eligible]"]; ASSIGNED -> DELIVERING [label="arrive pickup"]; DELIVERING -> IDLE [label="arrive dropoff / release"];
IDLE -> SEEKING_CHARGER [label="needs charge"]; ASSIGNED -> SEEKING_CHARGER [label="needs charge / requeue"]; DELIVERING -> SEEKING_CHARGER [label="needs charge / requeue"];
SEEKING_CHARGER -> CHARGING [label="arrive dock"]; CHARGING -> IDLE [label="charge = 100%"]; FAULTED -> IDLE [label="repair due"];
active [shape=note,fillcolor="#fdf3db",label="Any active state:\\nIDLE, ASSIGNED, DELIVERING,\\nSEEKING_CHARGER, CHARGING"];
active -> FAULTED [style=dashed,label="fault / release order,\\nclear claim [faults ≤ limit]"];
active -> DECOMMISSIONED [style=dashed,label="fault / release order,\\nclear claim [faults > limit]"];
DECOMMISSIONED [fillcolor="#f8e3e3"];
}''')
# A real UML sequence diagram using fixed lifeline coordinates; SVG is editable.
# Display exact operation calls and return values, with alt frame.
from xml.sax.saxutils import escape
names=["SimulationEngine","AStarPathFinder","MovementCoordinator","ReservationTable","Robot"]
xs=[105,365,625,885,1145]
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="970" viewBox="0 0 1260 970">','<rect width="1260" height="970" fill="white"/>','<defs><marker id="arrow" markerWidth="9" markerHeight="7" refX="8" refY="3.5" orient="auto"><path d="M0,0 L8,3.5 L0,7 z" fill="#25485a"/></marker></defs>']
def txt(x,y,t,size=15,anchor='middle',bold=False):svg.append(f'<text x="{x}" y="{y}" font-family="Arial" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="#17364a">{escape(t)}</text>')
for x,n in zip(xs,names):
    svg.append(f'<rect x="{x-105}" y="12" width="210" height="42" rx="5" fill="#dbeaf0" stroke="#35566a"/>')
    txt(x,38,n,15,bold=True)
    svg.append(f'<line x1="{x}" y1="54" x2="{x}" y2="940" stroke="#8299a5" stroke-dasharray="5 5"/>')
def msg(a,b,y,label,ret=False):
    x,z=xs[a],xs[b]
    svg.append(f'<line x1="{x}" y1="{y}" x2="{z}" y2="{y}" stroke="#25485a" stroke-width="1.6" {"stroke-dasharray=\"6 4\"" if ret else ""} marker-end="url(#arrow)"/>')
    txt((x+z)/2,y-7,label,13)
msg(0,1,100,"find_path(grid, start, goal, robot)")
msg(1,0,140,"path: (A, ...)",True)
msg(0,2,185,"request_move(robot, A)")
msg(2,3,225,"holder(layer, A)")
msg(3,2,265,"other robot ID",True)
msg(2,0,305,"CELL_RESERVED",True)
svg.append('<rect x="18" y="325" width="1224" height="583" fill="none" stroke="#35566a" stroke-width="1.4"/>')
svg.append('<rect x="18" y="325" width="65" height="25" fill="#dbeaf0" stroke="#35566a"/>');txt(50,343,"alt",13,bold=True)
txt(94,348,"[alternate route exists and first step is free]",14,'start',True)
msg(0,1,400,"find_path(..., avoid={A})")
msg(1,0,440,"alternate: (B, ...)",True)
msg(0,2,486,"request_move(robot, B)")
msg(2,3,528,"holder(layer, B)")
msg(3,2,570,"None",True)
msg(2,3,610,"reserve(robot, B)")
msg(2,0,650,"None (approved)",True)
msg(0,4,700,"move(B) / deduct battery")
txt(105,745,"Log MOVE_APPROVED",14,bold=True)
svg.append('<line x1="18" y1="765" x2="1242" y2="765" stroke="#35566a" stroke-dasharray="8 4"/>')
txt(34,790,"[no alternative or second proposal refused]",14,'start',True)
msg(0,2,840,"blocked(robot, A)")
msg(2,3,877,"holder(layer, A) → wait-for edge")
svg.append('</svg>')
(D/'sequence.svg').write_text('\n'.join(svg))
