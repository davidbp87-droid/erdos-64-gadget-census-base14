// Exact DFS census v2 with domain propagation.
// Gadget designs {K1,K3,H7,H8*} on cubic base, avoid C4/C8/C16, total size <= cap.
// Crossing lengths over base cycle C = [L+sum lo, sum size] exactly (full S-intervals).
// Avoid T in {4,8,16} iff sum size <= T-1 or sum lo >= T-L+1.
// Usage: census64_dfs2 <cap> < graph6lines
#include <bits/stdc++.h>
using namespace std;
int SZ[8] = {1,3,7,7,7,8,8,8};
int LO[8][3];
struct CycleInfo{
  vector<int> v; vector<int> unused; int L;
  int need[3];
};
int m, cap;
vector<CycleInfo> cycles;
vector<vector<pair<int,int>>> cyc_pos_at;
vector<int> asg;
long long nodes=0; long long node_limit=0; bool aborted=false;
bool found=false;
vector<int> solution;

// propagate domains; return false if contradiction. dom[v] bitmask over options (assigned: single bit)
bool propagate(vector<int>& dom){
  bool changed=true;
  while(changed){
    changed=false;
    // cap: sum of min sizes <= cap
    int minsum=0;
    for(int v=0;v<m;v++){
      if(dom[v]==0) return false;
      int mn=100; for(int o=0;o<8;o++) if(dom[v]>>o&1) mn=min(mn,SZ[o]);
      minsum+=mn;
    }
    if(minsum>cap) return false;
    for(auto& c: cycles){
      // per position: min/max size, min/max lo over domain
      int L=c.L;
      int minsize[16],maxlo[16];
      int sum_minsize=0,sum_maxlo=0;
      for(int i=0;i<L;i++){
        int v=c.v[i]; int mn=100,mx=-1;
        for(int o=0;o<8;o++) if(dom[v]>>o&1){ mn=min(mn,SZ[o]); mx=max(mx,LO[o][c.unused[i]]); }
        minsize[i]=mn; maxlo[i]=mx; sum_minsize+=mn; sum_maxlo+=mx;
      }
      const int Ts[3]={4,8,16};
      for(int t=0;t<3;t++){
        int need=c.need[t]; if(need<0) continue;
        bool small_possible = sum_minsize <= Ts[t]-1;
        bool lo_possible = sum_maxlo >= need;
        if(!small_possible && !lo_possible) return false;
        // arc consistency: option o at position i needs support in small or lo branch
        for(int i=0;i<L;i++){
          int v=c.v[i]; int nd=dom[v];
          for(int o=0;o<8;o++) if(dom[v]>>o&1){
            bool sup_small = SZ[o]+(sum_minsize-minsize[i]) <= Ts[t]-1;
            bool sup_lo = LO[o][c.unused[i]]+(sum_maxlo-maxlo[i]) >= need;
            if(!sup_small && !sup_lo) nd&=~(1<<o);
          }
          if(nd==0) return false;
          if(nd!=dom[v]){ dom[v]=nd; changed=true; }
        }
      }
    }
  }
  return true;
}
void dfs(vector<int> dom){
  if(found||aborted) return;
  if(node_limit && ++nodes>node_limit){aborted=true;return;}
  if(!propagate(dom)) return;
  int bestv=-1,bestcnt=100;
  for(int v=0;v<m;v++){
    int cnt=__builtin_popcount(dom[v]);
    if(cnt>1 && cnt<bestcnt){bestcnt=cnt;bestv=v;}
  }
  if(bestv<0){
    int tot=0; solution.assign(m,-1);
    for(int v=0;v<m;v++){ int o=__builtin_ctz(dom[v]); solution[v]=o; tot+=SZ[o]; }
    if(tot<=cap) found=true;
    return;
  }
  static const int order[8]={5,6,7,2,3,4,1,0};
  for(int oi=0;oi<8;oi++){
    int o=order[oi];
    if(!(dom[bestv]>>o&1)) continue;
    vector<int> nd=dom; nd[bestv]=(1<<o);
    dfs(nd);
    if(found) return;
  }
}
vector<vector<int>> decode_g6(const string& line){
  int n=line[0]-63;
  vector<vector<int>> a(n);
  vector<int> bits;
  for(size_t i=1;i<line.size();i++){int v=line[i]-63; for(int k=5;k>=0;k--) bits.push_back((v>>k)&1);}
  int idx=0;
  for(int j=1;j<n;j++) for(int i=0;i<j;i++){ if(bits[idx]){a[i].push_back(j);a[j].push_back(i);} idx++; }
  return a;
}
int main(int argc,char**argv){
  cap=atoi(argv[1]); if(argc>2) node_limit=atoll(argv[2]);
  for(int u=0;u<3;u++){ LO[0][u]=0; LO[1][u]=1; }
  for(int s=0;s<3;s++) for(int u=0;u<3;u++){ LO[2+s][u]=(u==s?3:2); LO[5+s][u]=(u==s?2:3); }
  string line; int base_idx=0;
  while(cin>>line){
    auto adj=decode_g6(line); m=adj.size();
    int slot[64][64]; memset(slot,-1,sizeof slot);
    for(int i=0;i<m;i++) for(int j=0;j<(int)adj[i].size();j++) slot[i][adj[i][j]]=j;
    cycles.clear();
    vector<int> path; vector<char> inp(m,0);
    function<void(int)> gen=[&](int u){
      for(int v:adj[u]){
        if(v==path[0] && (int)path.size()>=3 && path[1]<u){
          CycleInfo c; c.v=path; c.L=path.size();
          for(int i=0;i<c.L;i++){
            int vert=path[i], prev=path[(i+c.L-1)%c.L], nxt=path[(i+1)%c.L];
            int used_mask=(1<<slot[vert][prev])|(1<<slot[vert][nxt]);
            int un=0; while(used_mask>>un&1) un++;
            c.unused.push_back(un);
          }
          const int Ts[3]={4,8,16};
          for(int t=0;t<3;t++){ int need=Ts[t]-c.L+1; c.need[t]= need<=0?-1:need; }
          cycles.push_back(c);
        } else if(v>path[0] && !inp[v] && (int)path.size()<16){
          inp[v]=1; path.push_back(v); gen(v); path.pop_back(); inp[v]=0;
        }
      }
    };
    for(int s=0;s<m;s++){ path={s}; inp.assign(m,0); inp[s]=1; gen(s); }
    found=false; nodes=0; aborted=false;
    auto t0=chrono::steady_clock::now();
    vector<int> dom(m,0xFF);
    dfs(dom);
    double dt=chrono::duration<double>(chrono::steady_clock::now()-t0).count();
    printf("base %d m=%d cap=%d %s cycles=%zu nodes=%lld time=%.3f",base_idx,m,cap,found?"SAT":(aborted?"UNKNOWN":"UNSAT"),cycles.size(),nodes,dt);
    if(found){ printf(" asg="); for(int o:solution) printf("%d",o); int tot=0; for(int o:solution)tot+=SZ[o]; printf(" n=%d",tot); }
    printf(" g6=%s\n",line.c_str());
    fflush(stdout);
    base_idx++;
  }
  return 0;
}
