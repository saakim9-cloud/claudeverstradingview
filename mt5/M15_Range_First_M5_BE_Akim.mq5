//+------------------------------------------------------------------+
//| M15 Range Breakout + First M5 Candle [Akim] - SL AU BREAK-EVEN   |
//| Expert Advisor MetaTrader 5, memes regles que la version Pine.   |
//|                                                                  |
//| 1. Range = HIGH / LOW de la bougie M15 de 14h30 a Paris.         |
//| 2. BUY  : 1re bougie M5 cloturee ENTIEREMENT au-dessus du range. |
//|    SELL : 1re bougie M5 cloturee ENTIEREMENT en dessous.         |
//|    La couleur de la bougie n'a aucune importance.                |
//| 3. Un seul signal par range, une seule position a la fois.       |
//| 4. TP 31 points, pas de SL a l'ouverture.                        |
//| 5. A +25 points de gain, le SL se place au prix d'entree.        |
//| ATTENTION : avant ce moment, la perte est sans limite.           |
//+------------------------------------------------------------------+
#property copyright "Akim"
#property version   "1.00"
#property description "M15 Range Breakout + premiere bougie M5 hors du range, quelle que soit sa couleur"

#include <Trade\Trade.mqh>

enum ENUM_AK_MODE
  {
   AK_ORDERS  = 0, // Ordres automatiques
   AK_SIGNALS = 1  // Signaux seuls (aucun ordre)
  };
enum ENUM_AK_ZONE
  {
   AK_TOKYO   = 0, // Tokyo
   AK_PARIS   = 1, // Paris
   AK_LONDON  = 2, // Londres
   AK_NEWYORK = 3, // New York
   AK_UTC     = 4  // UTC
  };
enum ENUM_AK_DST
  {
   AK_DST_US   = 0, // Dates americaines (le plus courant)
   AK_DST_EU   = 1, // Dates europeennes
   AK_DST_NONE = 2  // Pas d'heure d'ete
  };
enum ENUM_AK_SL
  {
   AK_SL_PCT    = 0, // % du prix
   AK_SL_RANGE  = 1, // Cote oppose du range
   AK_SL_CANDLE = 2, // Extreme de la bougie de signal
   AK_SL_POINTS = 3, // Distance fixe en points
   AK_SL_NONE   = 4  // Aucun (seulement le break-even)
  };
enum ENUM_AK_TP
  {
   AK_TP_PCT    = 0, // % du prix
   AK_TP_RR     = 1, // Ratio Risk/Reward
   AK_TP_POINTS = 2  // Distance fixe en points
  };

input group "Mode"
input ENUM_AK_MODE InpMode       = AK_ORDERS; // Mode
input bool         InpAllowReal  = false;     // Autoriser les ordres sur un compte REEL

input group "Bougie de reference M15"
input ENUM_AK_ZONE InpZone       = AK_PARIS;  // Fuseau de la bougie
input int          InpHour       = 14;        // Heure d'ouverture
input int          InpMinute     = 30;        // Minute d'ouverture (0, 15, 30, 45)
input double       InpHours      = 0;         // Duree de trading apres le range en heures (0 = sans limite)

input group "Heure du broker"
input bool         InpAutoOffset = true;      // Detecter le decalage tout seul (direct et testeur)
input int          InpServerGmt  = 2;         // Si detection desactivee : decalage GMT en HIVER
input ENUM_AK_DST  InpServerDst  = AK_DST_US; // Si detection desactivee : heure d'ete du broker

input group "Signaux"
input bool         InpBuy        = true;      // Activer BUY
input bool         InpSell       = true;      // Activer SELL
input bool         InpDraw       = true;      // Dessiner range, signaux, SL et TP
input bool         InpAlert      = true;      // Alerte a l'ecran
input bool         InpPush       = false;     // Notification sur le telephone

input group "Stop Loss et Take Profit"
input ENUM_AK_SL   InpSlMode     = AK_SL_NONE; // Stop Loss de depart
input double       InpSlPct      = 0.5;       // SL : % du prix
input double       InpSlPoints   = 99;        // SL : distance fixe en points
input ENUM_AK_TP   InpTpMode     = AK_TP_POINTS; // Take Profit
input double       InpTpPct      = 0.5;       // TP : % du prix
input double       InpTpRR       = 2.0;       // TP : ratio Risk/Reward
input double       InpTpPoints   = 31;        // TP : distance fixe en points
input double       InpBePoints   = 25;        // Break-even : gain en points qui place le SL a l'entree (0 = non)
input double       InpPoint      = 0.1;       // Valeur d'un point en prix (or : 0.1)

input group "Taille de position"
input double       InpRiskPct    = 0.5;       // Risque par trade en % du capital
input double       InpFixedLot   = 0.21;      // Lot fixe, obligatoire sans SL de depart (0 = risque en %)
input bool         InpForceMin   = false;     // Petit capital : prendre le lot minimum quand meme (risque plus eleve)
input int          InpDeviation  = 50;        // Glissement maximal en points MT5
input long         InpMagic      = 14300908;  // Numero magique

//--- etats du moteur, identiques a la version Pine
#define NO_RANGE   0 // range M15 pas encore cloture
#define WAIT_BREAK 1 // attente de cassure
#define DONE_BUY   2 // BUY donne, verrouille jusqu'au prochain range
#define DONE_SELL  3 // SELL donne, verrouille jusqu'au prochain range

#define BAR_SEC    300   // duree d'une bougie M5
#define RANGE_SEC  900   // duree d'une bougie M15
#define MAX_DELAY  60    // un signal vieux de plus de 60 s n'est jamais execute
#define REPLAY     1500  // bougies M5 relues au demarrage
#define PREFIX     "AKBE_"

struct Setup
  {
   long              ref;      // ouverture de la bougie M15 de reference (UTC)
   double            hi;
   double            lo;
   bool              locked;   // range cloture
   int               state;
   int               side;     // cote casse : 1 au-dessus, -1 en dessous, 0 aucun
   long              breakUtc; // cloture de la bougie qui a casse (= signal)
   long              sigUtc;   // cloture de la bougie de signal
  };

CTrade   trade;
Setup    g;
datetime g_lastBar = 0;     // derniere bougie M5 cloturee deja traitee
long     g_live    = 0;     // decalage du serveur mesure en direct (secondes)
bool     g_tester  = false;
bool     g_canTrade = false;
long     g_prevBar  = 0;     // bougie precedente, pour reperer la pause quotidienne
int      g_badBreak = 0;     // pauses quotidiennes d'affilee a la mauvaise heure
long     g_breakOff = 0;     // testeur : decalage deduit de la reprise quotidienne de l'or
long     g_lastSeen = 0;     // testeur : derniere valeur observee, pour confirmation
bool     g_known    = false; // testeur : decalage deja deduit

//+------------------------------------------------------------------+
//| Fuseaux horaires                                                 |
//+------------------------------------------------------------------+
long MonthDay(const int year,const int mon,const int day)
  {
   MqlDateTime d;
   ZeroMemory(d);
   d.year=year;
   d.mon=mon;
   d.day=day;
   return((long)StructToTime(d));
  }

int WeekDay(const long t)
  {
   MqlDateTime d;
   TimeToStruct((datetime)t,d);
   return(d.day_of_week);
  }

int YearOf(const long t)
  {
   MqlDateTime d;
   TimeToStruct((datetime)t,d);
   return(d.year);
  }

// n-ieme dimanche du mois, a 00:00 UTC
long NthSunday(const int year,const int mon,const int n)
  {
   long t=MonthDay(year,mon,1);
   return(t+(((7-WeekDay(t))%7)+7*(n-1))*86400);
  }

// dernier dimanche d'un mois de 31 jours, a 00:00 UTC
long LastSunday(const int year,const int mon)
  {
   long t=MonthDay(year,mon,31);
   return(t-WeekDay(t)*86400);
  }

bool IsDstUS(const long utc)
  {
   int y=YearOf(utc);
   return(utc>=NthSunday(y,3,2)+7*3600 && utc<NthSunday(y,11,1)+6*3600);
  }

bool IsDstEU(const long utc)
  {
   int y=YearOf(utc);
   return(utc>=LastSunday(y,3)+3600 && utc<LastSunday(y,10)+3600);
  }

// decalage du fuseau par rapport a UTC, en secondes
long ZoneOffset(const ENUM_AK_ZONE zone,const long utc)
  {
   switch(zone)
     {
      case AK_TOKYO:
         return(9*3600);
      case AK_PARIS:
         return(IsDstEU(utc) ? 2*3600 : 3600);
      case AK_LONDON:
         return(IsDstEU(utc) ? 3600 : 0);
      case AK_NEWYORK:
         return(IsDstUS(utc) ? -4*3600 : -5*3600);
      default:
         return(0);
     }
  }

// decalage du serveur du broker par rapport a UTC, en secondes
long ServerOffset(const long server)
  {
   if(InpAutoOffset && !g_tester)
      return(g_live);
   if(InpAutoOffset && g_known)
      return(g_breakOff);
   long utc=server-InpServerGmt*3600;
   bool dst=(InpServerDst==AK_DST_US && IsDstUS(utc)) || (InpServerDst==AK_DST_EU && IsDstEU(utc));
   return((InpServerGmt+(dst ? 1 : 0))*3600);
  }

// dans le testeur, TimeGMT() vaut l'heure du serveur : la mesure n'est faite qu'en direct
void MeasureOffset()
  {
   if(!g_tester)
      g_live=(long)MathRound((double)((long)TimeTradeServer()-(long)TimeGMT())/1800.0)*1800;
  }

// L'or reprend chaque jour a 18h00 New York apres une pause d'environ 1 h.
// Testeur : on en deduit le decalage du broker. En direct : on verifie qu'il est juste.
void CheckOffset(const long server)
  {
   long gap=server-g_prevBar;
   // pause quotidienne (environ 1 h), week-end (49 h) ou week-end de Paques (73 h)
   bool isBreak=(g_prevBar>0 && ((gap>=3300 && gap<=7200) || (gap>=47*3600 && gap<=76*3600)));
   g_prevBar=server;
   if(!isBreak)
      return;
   long utc=server-ServerOffset(server);
   long diff=((utc+ZoneOffset(AK_NEWYORK,utc))%86400)-18*3600;
   if(diff<=-12*3600)
      diff+=86400;
   if(diff>12*3600)
      diff-=86400;
   if(InpAutoOffset && g_tester)
     {
      long seen=(long)MathRound((double)(ServerOffset(server)+diff)/1800.0)*1800;
      // un jour ferie peut decaler une reprise : une nouvelle valeur doit etre vue deux fois
      // de suite, sauf au changement d'heure (un week-end de mars, octobre ou novembre)
      MqlDateTime d;
      TimeToStruct((datetime)(server-7200),d); // -2 h : date du dimanche soir
      bool dstWeek=(gap>86400 && (d.mon==3 || d.mon==10 || d.mon==11) && MathAbs((double)(seen-g_breakOff))==3600);
      if(!g_known || seen==g_lastSeen || dstWeek)
        {
         if(!g_known)
            PrintFormat("Decalage du broker detecte dans le testeur : GMT%+.1f",seen/3600.0);
         g_breakOff=seen;
         g_known=true;
        }
      g_lastSeen=seen;
      return;
     }
   g_badBreak=(MathAbs((double)diff)>=1800 ? g_badBreak+1 : 0);
   if(g_badBreak==3)
      PrintFormat("ATTENTION : le %s, le decalage du broker semble faux de %+.1f h. Corrige les parametres Heure du broker.",
                  TimeToString((datetime)server,TIME_DATE),diff/3600.0);
  }

string ParisTime(const long utc)
  {
   return(TimeToString((datetime)(utc+ZoneOffset(AK_PARIS,utc)),TIME_DATE|TIME_MINUTES));
  }

//+------------------------------------------------------------------+
//| Moteur : analyse UNE bougie M5 cloturee. 1 = BUY, -1 = SELL      |
//+------------------------------------------------------------------+
int Step(const double h,const double l,const double c,const long closeUtc)
  {
   int sig=0;
   if(g.state!=WAIT_BREAK)
      return(0);
   // bougie ENTIEREMENT hors du range, meches comprises ; la couleur n'est jamais testee
   if(InpBuy && l>g.hi && c>g.hi)
      sig=1;
   else
      if(InpSell && h<g.lo && c<g.lo)
         sig=-1;
   if(sig!=0)
     {
      g.state=(sig==1 ? DONE_BUY : DONE_SELL);
      g.side=sig;
      g.breakUtc=closeUtc;
     }
   return(sig);
  }

//+------------------------------------------------------------------+
//| Traite une bougie M5 cloturee. live = vient de se cloturer       |
//+------------------------------------------------------------------+
void ProcessBar(const MqlRates &b,const bool live)
  {
   CheckOffset((long)b.time);
   long utc=(long)b.time-ServerOffset((long)b.time);
   long local=utc+ZoneOffset(InpZone,utc);
   int  minute=(int)((local%86400)/60);
   int  first=InpHour*60+InpMinute;
   bool inRef=(minute>=first && minute<first+15);

   if(inRef)
     {
      long ref=utc-(long)(minute-first)*60;
      if(ref!=g.ref) // nouvelle bougie de reference = reinitialisation complete
        {
         ZeroMemory(g);
         g.ref=ref;
        }
      g.hi=(g.hi==0 ? b.high : MathMax(g.hi,b.high));
      g.lo=(g.lo==0 ? b.low  : MathMin(g.lo,b.low));
     }

   // le range n'est utilisable qu'une fois la bougie M15 cloturee
   if(!g.locked && g.hi>0 && utc+BAR_SEC>=g.ref+RANGE_SEC)
     {
      g.locked=true;
      g.state=WAIT_BREAK;
     }

   int sig=0;
   if(g.locked && !inRef && !Expired(utc))
      sig=Step(b.high,b.low,b.close,utc+BAR_SEC);
   if(InpDraw && g.locked)
      DrawRange((long)b.time+BAR_SEC);
   if(sig==0)
      return;

   g.sigUtc=utc+BAR_SEC;
   double risk=InpSlPoints*InpPoint;
   if(InpSlMode==AK_SL_PCT)
      risk=b.close*InpSlPct/100.0;
   if(InpSlMode==AK_SL_RANGE)
      risk=(sig==1 ? b.close-g.lo : g.hi-b.close);
   if(InpSlMode==AK_SL_CANDLE)
      risk=(sig==1 ? b.close-b.low : b.high-b.close);
   double reward=InpTpPoints*InpPoint;
   if(InpTpMode==AK_TP_PCT)
      reward=b.close*InpTpPct/100.0;
   if(InpTpMode==AK_TP_RR)
      reward=risk*InpTpRR;
   double sl=(InpSlMode==AK_SL_NONE ? 0 : RoundPrice(b.close-sig*risk)); // 0 = pas de SL de depart
   double tp=RoundPrice(b.close+sig*reward);

   if(InpDraw)
      DrawSignal(b,sig,sl,tp);
   if(!live)
      return;

   string msg=StringFormat("%s %s | Entree %s | SL %s | TP %s | %s (Paris)",(sig==1 ? "BUY" : "SELL"),_Symbol,
                           DoubleToString(b.close,_Digits),(sl>0 ? DoubleToString(sl,_Digits) : "AU BREAK-EVEN"),DoubleToString(tp,_Digits),ParisTime(g.sigUtc));
   Print(msg);
   if(InpAlert)
      Alert(msg);
   if(InpPush)
      SendNotification(msg);
   if(InpMode==AK_ORDERS)
      OpenTrade(sig,sl,tp,(long)b.time+BAR_SEC);
  }

bool Expired(const long utc)
  {
   return(InpHours>0 && utc>=g.ref+RANGE_SEC+(long)(InpHours*3600));
  }

//+------------------------------------------------------------------+
//| Ordres                                                           |
//+------------------------------------------------------------------+
double RoundPrice(const double p)
  {
   double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   return(NormalizeDouble(tick>0 ? MathRound(p/tick)*tick : p,_Digits));
  }

// sur un compte netting, toute position du symbole bloque l'entree
bool HasPosition()
  {
   bool netting=(AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      if(PositionGetTicket(i)==0 || PositionGetString(POSITION_SYMBOL)!=_Symbol)
         continue;
      if(netting || PositionGetInteger(POSITION_MAGIC)==InpMagic)
         return(true);
     }
   return(false);
  }

// 0 = impossible de respecter le risque demande
double CalcLots(const ENUM_ORDER_TYPE type,const double price,const double sl)
  {
   double lots=InpFixedLot;
   if(lots<=0)
     {
      double loss=0;
      if(!OrderCalcProfit(type,_Symbol,1.0,price,sl,loss) || loss>=0)
         return(0);
      lots=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPct/100.0/MathAbs(loss);
     }
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   if(step>0)
      lots=MathFloor(lots/step+0.0000001)*step;
   lots=NormalizeDouble(MathMin(lots,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX)),8);
   double minLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   if(lots<minLot)
     {
      if(!InpForceMin)
        {
         Print("Pas d'ordre : capital trop petit, le lot minimum depasse le risque de ",DoubleToString(InpRiskPct,2)," %.");
         return(0);
        }
      lots=minLot;
     }
   double margin=0;
   if(!OrderCalcMargin(type,_Symbol,lots,price,margin) || margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     {
      Print("Pas d'ordre : marge insuffisante.");
      return(0);
     }
   return(lots);
  }

void OpenTrade(const int sig,const double sl,const double tp,const long closeServer)
  {
   if(!g_canTrade)
     {
      Print("Pas d'ordre : compte reel non autorise dans les parametres.");
      return;
     }
   if((long)TimeCurrent()-closeServer>MAX_DELAY)
     {
      Print("Pas d'ordre : signal trop ancien.");
      return;
     }
   if(HasPosition())
     {
      Print("Pas d'ordre : une position est deja ouverte.");
      return;
     }
   ENUM_ORDER_TYPE type=(sig==1 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL);
   double price=SymbolInfoDouble(_Symbol,sig==1 ? SYMBOL_ASK : SYMBOL_BID);
   // le prix a deja depasse le SL ou le TP : on ne court pas apres
   if((sig==1 && (price<=sl || price>=tp)) || (sig==-1 && ((sl>0 && price>=sl) || price<=tp)))
     {
      Print("Pas d'ordre : le prix a deja depasse le SL ou le TP.");
      return;
     }
   double lots=CalcLots(type,price,sl);
   if(lots<=0)
      return;
   bool sent=(sig==1 ? trade.Buy(lots,_Symbol,price,sl,tp,"M15 First M5") : trade.Sell(lots,_Symbol,price,sl,tp,"M15 First M5"));
   if(!sent || (trade.ResultRetcode()!=TRADE_RETCODE_DONE && trade.ResultRetcode()!=TRADE_RETCODE_PLACED))
      Print("Ordre refuse : ",trade.ResultRetcode()," ",trade.ResultRetcodeDescription());
  }

// Break-even : verifie a chaque tick, uniquement sur les positions de ce robot
void ManageBreakEven()
  {
   static datetime lastTry=0;
   if(InpBePoints<=0 || TimeCurrent()==lastTry)
      return;
   for(int i=PositionsTotal()-1; i>=0; i--)
     {
      ulong ticket=PositionGetTicket(i);
      if(ticket==0 || PositionGetString(POSITION_SYMBOL)!=_Symbol || PositionGetInteger(POSITION_MAGIC)!=InpMagic)
         continue;
      bool   isBuy=(PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY);
      double open=PositionGetDouble(POSITION_PRICE_OPEN);
      double sl=PositionGetDouble(POSITION_SL);
      double be=RoundPrice(open);
      double gain=(isBuy ? SymbolInfoDouble(_Symbol,SYMBOL_BID)-open : open-SymbolInfoDouble(_Symbol,SYMBOL_ASK));
      bool   done=(isBuy ? sl>=be-_Point/2 : (sl>0 && sl<=be+_Point/2));
      if(done || gain<InpBePoints*InpPoint)
         continue;
      lastTry=TimeCurrent(); // en cas de refus, nouvel essai a la seconde suivante
      if(trade.PositionModify(ticket,be,PositionGetDouble(POSITION_TP)))
         Print("SL place au prix d'entree : ",DoubleToString(be,_Digits));
      else
         Print("Break-even refuse : ",trade.ResultRetcode()," ",trade.ResultRetcodeDescription());
     }
  }

//+------------------------------------------------------------------+
//| Affichage                                                        |
//+------------------------------------------------------------------+
void Segment(const string name,const long t1,const long t2,const double p,const color col,const ENUM_LINE_STYLE style,const int width)
  {
   if(ObjectFind(0,name)<0)
     {
      ObjectCreate(0,name,OBJ_TREND,0,(datetime)t1,p,(datetime)t2,p);
      ObjectSetInteger(0,name,OBJPROP_COLOR,col);
      ObjectSetInteger(0,name,OBJPROP_STYLE,style);
      ObjectSetInteger(0,name,OBJPROP_WIDTH,width);
      ObjectSetInteger(0,name,OBJPROP_RAY_RIGHT,false);
      ObjectSetInteger(0,name,OBJPROP_SELECTABLE,false);
      ObjectSetString(0,name,OBJPROP_TOOLTIP,name+" "+DoubleToString(p,_Digits));
     }
   else
      ObjectMove(0,name,1,(datetime)t2,p);
  }

void DrawRange(const long endServer)
  {
   long start=g.ref+ServerOffset(endServer);
   string id=IntegerToString(g.ref);
   Segment(PREFIX+"HIGH_"+id,start,endServer,g.hi,clrTeal,STYLE_SOLID,2);
   Segment(PREFIX+"LOW_"+id,start,endServer,g.lo,clrMaroon,STYLE_SOLID,2);
  }

void DrawSignal(const MqlRates &b,const int sig,const double sl,const double tp)
  {
   string id=IntegerToString(g.ref);
   long t1=(long)b.time;
   long t2=t1+7200;
   string name=PREFIX+(sig==1 ? "BUY_" : "SELL_")+id;
   ObjectCreate(0,name,sig==1 ? OBJ_ARROW_BUY : OBJ_ARROW_SELL,0,b.time,sig==1 ? b.low : b.high);
   ObjectSetInteger(0,name,OBJPROP_SELECTABLE,false);
   Segment(PREFIX+"ENTREE_"+id,t1,t2,b.close,clrGray,STYLE_DASH,1);
   if(sl>0)
      Segment(PREFIX+"SL_"+id,t1,t2,sl,clrRed,STYLE_DASH,1);
   Segment(PREFIX+"TP_"+id,t1,t2,tp,clrGreen,STYLE_DASH,1);
  }

void Panel(const long nowUtc)
  {
   string status="ATTENTE DE CASSURE";
   if(g.state==DONE_BUY)
      status="BUY";
   else
      if(g.state==DONE_SELL)
         status="SELL";
      else
         if(!g.locked)
            status="ATTENTE DU RANGE M15";
         else
            if(Expired(nowUtc))
               status="PERIODE TERMINEE";
   string brk="NON";
   if(g.side!=0)
      brk=(g.side==1 ? "AU-DESSUS " : "EN DESSOUS ")+ParisTime(g.breakUtc);
   string mode="signaux seuls";
   if(InpMode==AK_ORDERS)
      mode=(g_canTrade ? "ordres automatiques" : "compte reel NON autorise, signaux seuls");
   Comment("M15 Range + First M5 + BE [Akim] : ",mode,
           (g_badBreak>=3 ? "\n*** DECALAGE DU BROKER A CORRIGER, voir le journal ***" : ""),
           "\nBougie de reference : ",(g.ref>0 ? ParisTime(g.ref)+" (Paris)" : "-"),
           "\nHIGH M15 : ",(g.locked ? DoubleToString(g.hi,_Digits) : "-"),
           "\nLOW M15 : ",(g.locked ? DoubleToString(g.lo,_Digits) : "-"),
           "\nCassure : ",brk,
           "\nStatut : ",status,
           "\nSignal : ",(g.sigUtc>0 ? ParisTime(g.sigUtc)+" (Paris)" : "-"));
  }

//+------------------------------------------------------------------+
//| Evenements MT5                                                   |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpHour<0 || InpHour>23 || InpMinute<0 || InpMinute>45 || InpMinute%15!=0)
     {
      Print("Heure de reference invalide : minute = 0, 15, 30 ou 45.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpRiskPct<=0 && InpFixedLot<=0)
     {
      Print("Indique un risque en % ou un lot fixe.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpSlMode==AK_SL_NONE && InpFixedLot<=0)
     {
      Print("Sans SL de depart, le risque en % ne peut pas etre calcule : indique un lot fixe.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   g_tester=(MQLInfoInteger(MQL_TESTER)!=0);
   g_canTrade=(g_tester || InpAllowReal || AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_REAL);
   ZeroMemory(g);
   g_lastBar=0;
   g_prevBar=0;
   g_badBreak=0;
   g_known=false;
   g_lastSeen=0;
   MeasureOffset();
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpDeviation);
   trade.SetTypeFillingBySymbol(_Symbol);
   long now=(long)TimeCurrent();
   if(!g_tester)
      PrintFormat("Decalage du broker : GMT%+.1f. Verifie que l'heure de Paris affichee est juste : %s",
                  ServerOffset(now)/3600.0,ParisTime(now-ServerOffset(now)));
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   Comment("");
   ObjectsDeleteAll(0,PREFIX);
  }

void OnTick()
  {
   ManageBreakEven();
   datetime current=iTime(_Symbol,PERIOD_M5,0);
   if(current==0)
      return;
   MqlRates rates[];
   // demarrage : relit l'historique pour retrouver le range en cours, sans envoyer d'ordre
   if(g_lastBar==0)
     {
      int n=CopyRates(_Symbol,PERIOD_M5,1,REPLAY,rates);
      if(n<=0)
         return;
      for(int i=0; i<n; i++)
         ProcessBar(rates[i],false);
      g_lastBar=rates[n-1].time;
      Panel((long)current-ServerOffset((long)current));
      return;
     }
   if(iTime(_Symbol,PERIOD_M5,1)==g_lastBar)
      return; // aucune nouvelle bougie cloturee
   int n=CopyRates(_Symbol,PERIOD_M5,(datetime)((long)g_lastBar+1),(datetime)((long)current-1),rates);
   if(n<=0)
      return;
   MeasureOffset();
   for(int i=0; i<n; i++)
      ProcessBar(rates[i],i==n-1);
   g_lastBar=rates[n-1].time;
   Panel((long)current-ServerOffset((long)current));
  }
//+------------------------------------------------------------------+
