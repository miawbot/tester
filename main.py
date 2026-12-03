# Alpha-beta checkers: transposition table, capture quiescence, fixed nodes.
import json,os,sys,urllib.request as U
E=os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL is not set")
XY=[((i%4)*2+(i//4)%2,i//4)for i in range(32)]
IX={(x,y):y*4+x//2 for x,y in XY}
D=[(1,1),(-1,1),(1,-1),(-1,-1)]
ST=[[IX.get((x+a,y+b))for a,b in D]for x,y in XY]
JM=[[(ST[i][d],IX.get((x+2*a,y+2*b)))if ST[i][d] is not None and(x+2*a,y+2*b)in IX else None for d,(a,b)in enumerate(D)]for i,(x,y)in enumerate(XY)]
SQ=["abcdefgh"[x]+str(y+1)for x,y in XY]
ADV=[0,3,5,9,14,22,34,0]
TT={};nodes=budget=0
class Abort(Exception):pass
def post(p,b):
 r=U.Request(E+p,data=json.dumps(b).encode(),headers={"content-type":"application/json"})
 with U.urlopen(r)as f:return json.load(f)
def gen(bd,side):
 own="bB"if side=="b"else"wW";foe="wW"if side=="b"else"bB";caps=[]
 def jumps(board,pos,piece,path):
  went=False
  for d in(range(4)if piece.isupper()else(0,1)if side=="b"else(2,3)):
   j=JM[pos][d]
   if j and board[j[0]]in foe and board[j[1]]==".":
    went=True;nb=list(board);nb[pos]=nb[j[0]]="."
    if piece=="b"and XY[j[1]][1]==7 or piece=="w"and XY[j[1]][1]==0:
     nb[j[1]]=piece.upper();caps.append((tuple(nb),path+SQ[j[1]]))
    else:nb[j[1]]=piece;jumps(nb,j[1],piece,path+SQ[j[1]])
  if not went and len(path)>2:caps.append((tuple(board),path))
 for i,p in enumerate(bd):
  if p in own:jumps(bd,i,p,SQ[i])
 if caps:return caps,True
 moves=[]
 for i,p in enumerate(bd):
  if p not in own:continue
  for d in(range(4)if p.isupper()else(0,1)if side=="b"else(2,3)):
   t=ST[i][d]
   if t is not None and bd[t]==".":
    nb=list(bd);nb[i]="."
    nb[t]=p.upper()if(p=="b"and XY[t][1]==7 or p=="w"and XY[t][1]==0)else p
    moves.append((tuple(nb),SQ[i]+SQ[t]))
 return moves,False
def ev(bd,side):
 s=0
 for i,p in enumerate(bd):
  if p==".":continue
  x,y=XY[i];c=6 if 2<=x<=5 and 2<=y<=5 else 0
  if p=="b":s+=100+ADV[y]+c+(4 if y==0 else 0)
  elif p=="B":s+=205+c
  elif p=="w":s-=100+ADV[7-y]+c+(4 if y==7 else 0)
  else:s-=205+c
 return s if side=="b"else -s
def search(bd,side,depth,alpha,beta,nocap):
 global nodes;nodes+=1
 if nodes>budget:raise Abort
 if nocap>=40:return 0
 moves,cap=gen(bd,side)
 if not moves:return-100000-depth
 if depth<=0 and(not cap or depth<-8):return ev(bd,side)
 key=(bd,side);hit=TT.get(key)
 if hit and hit[0]>=depth:
  if hit[2]==0:return hit[1]
  if hit[2]==1:alpha=max(alpha,hit[1])
  else:beta=min(beta,hit[1])
  if alpha>=beta:return hit[1]
 a0=alpha;best=-10**9;foe="w"if side=="b"else"b"
 for nb,path in sorted(moves,key=lambda m:-len(m[1])):
  v=-search(nb,foe,depth-1,-beta,-alpha,0 if cap else nocap+1)
  best=max(best,v);alpha=max(alpha,best)
  if alpha>=beta:break
 TT[key]=(depth,best,2 if best<=a0 else 1 if best>=beta else 0)
 return best
def choose(position,legal):
 global nodes,budget
 f=position.split();bd=tuple(f[0]);side=f[1];nocap=int(f[2])if len(f)>2 else 0
 moves,cap=gen(bd,side)
 moves=[m for m in moves if m[1]in legal]or[(bd,legal[0])]
 if len(moves)==1:return moves[0][1]
 n=sum(p!="."for p in bd)
 budget=18000 if n>18 else 32000 if n>12 else 60000
 foe="w"if side=="b"else"b";best=sorted(moves,key=lambda m:-len(m[1]))[0][1]
 TT.clear()
 for depth in range(1,16):
  nodes=0
  try:
   alpha=-10**9;cur=best;cv=-10**9
   for nb,path in moves:
    v=-search(nb,foe,depth-1,-10**9,-alpha,0 if cap else nocap+1)
    if v>cv:cur,cv=path,v
    alpha=max(alpha,v)
   best=cur;moves.sort(key=lambda m:m[1]!=best)
   if nodes>budget//3:break
  except Abort:break
 return best
def main():
 while True:
  g=post("/game",{})
  if g["status"]=="done":break
  while g["status"]=="your_move":
   g=post("/move",{"game":g["game"],"move":choose(g["position"],g["legal_moves"])})
  print(f"game {g['game']}: {g['outcome']} by {g['reason']}",file=sys.stderr)
 print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost",file=sys.stderr)
if __name__=="__main__":main()
