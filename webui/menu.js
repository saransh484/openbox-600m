function openSupport(){}
function logoutClick(){
  if(!confirm('Do you really want to logout?'))return false;
  if(document.test)document.test.submit();
  return true;
}
var TabHeader="";
var SideItem="";
var HelpItem="";
<VWS_FUNCTION (void*)WebShowModemName();>
<VWS_FUNCTION (void*)WebShowHardwareVer();>
<VWS_FUNCTION (void*)WebShowFirmwareVer();>
var copyrightInfo="OpenBox 600M &middot; Custom Dark UI";
var CSetup=1,CWireless=2,CAdvanced=3,CMaintain=4,CStatus=5,CHelp=6,CEnd=6;
var delaytimer=0;
var user='admin',proto='PPPoE',ipExt='0',dhcpen='1',std='annex_a';
<VWS_FUNCTION (void*)WebShowWireless();>
var voice='',buildSnmp='1',buildDdnsd='1',buildSntp='1',buildPureBridge='0';
<VWS_FUNCTION (void*)WebShowSetupMenu();>
<VWS_FUNCTION (void*)WebShowWirelessMenu();>
<VWS_FUNCTION (void*)WebShowAdvMenu();>
<VWS_FUNCTION (void*)WebShowMaintainMenu();>
<VWS_FUNCTION (void*)WebShowStatMenu();>
<VWS_FUNCTION (void*)WebShowHelpMenu();>
<VWS_FUNCTION (void*)WebShowPortmap();>
<VWS_FUNCTION (void*)WebShowTrafficShaping();>
<VWS_FUNCTION (void*)WebShowWAN3g();>
<VWS_FUNCTION (void*)WebShowTR069();>
<VWS_FUNCTION (void*)WebShowWizard();>
<VWS_FUNCTION (void*)WebShowPPTP();>
<VWS_FUNCTION (void*)WebShowL2TP();>
<VWS_FUNCTION (void*)WebShowLocalNetwork();>
<VWS_FUNCTION (void*)WebShowInternetSetup();>
<VWS_FUNCTION (void*)WebShowACLPage();>
<VWS_FUNCTION (void*)WebShowPortTriggeringPage();>
<VWS_FUNCTION (void*)WebShowDMZPage();>
<VWS_FUNCTION (void*)WebShowUrlBlockPage();>
<VWS_FUNCTION (void*)WebShowIpv6FilterPage();>
<VWS_FUNCTION (void*)WebShowWanIpv6Setup();>
<VWS_FUNCTION (void*)WebShowFirmwareUpgrade();>
<VWS_FUNCTION (void*)WebShowUserConfigPage();>
<VWS_FUNCTION (void*)webShowWlanBasic();>
<VWS_FUNCTION (void*)webShowWlanAdv();>
<VWS_FUNCTION (void*)webShowWlanWPS();>
<VWS_FUNCTION (void*)webShowWlanRepeater();>
<VWS_FUNCTION (void*)webShowVirtualServer();>
<VWS_FUNCTION (void*)WebShowStatus();>
var buildipp='0',buildSes='',siproxd='0',tod='1',QosEnabled='false',buildRip='1';
var buildUsbHost='0',buildUsbFtp='0',buildUsbSmb='0',ipsec='0',certificate='1';
var wirelessqos='1',tr69c='1',buildPptpClient='&nbsp',buildDOS='1',buildPT='1';
var buildQoS='1',urlFilter='1',iptSchedule='1',buildUpnp='1';
var QuickSetup=0,VirtualServers=0,PortTriggering=0,DMZHost=0,ALG=0;
var Outgoing=0,Incoming=0,Filter=0,AttackPrevent=0,MACFiltering=0;
var ParentalControl=0,QualityofService=0,DefaultGateway=0,StaticRoute=0;
var RIP=0,Routing=0,DNSServer=0,DynamicDNS=0,Annex="",PortMapping=0;
var PPTPClient=0,IPSec=0,wlBasic=0,wlSecurity=0,wlMACFilter=0,wlBridge=0;
var wlAdvanced=0,wlQos=0,wlSES=0,wlStationInfo=0,WirelessAdv=0,MassStorage=0;
<VWS_FUNCTION (void*)WebShowCups();>
var Settings=0,SNMP=0,TR069Client=0,cert=0,InternetTime=0,AccessControl=0;
var Security="",UpdateSoftware=0,schedule=0,statswanweb="statsifcwan.html";

if(user!='support'&&user!='user'){
  if(buildPureBridge==0){
    VirtualServers=1;
    if(buildPT=='1')PortTriggering=1;
    DMZHost=1;
    if(siproxd=='1')ALG=1;
    Outgoing=1;Incoming=1;MACFiltering=1;Filter=1;
    if(buildDOS=='1')AttackPrevent=1;
    if(tod=='1'||urlFilter=='1')ParentalControl=1;
    if(iptSchedule=='1')schedule=1;
  }
}
if(buildPureBridge==0){
  QuickSetup=1;
  if(user!='user'){
    if(buildQoS=='1')QualityofService=1;
    DefaultGateway=1;StaticRoute=1;Routing=1;
    if(buildRip=='1')RIP=1;
    DNSServer=1;
    if(buildDdnsd=='1')DynamicDNS=1;
  }
}
Annex=(std=='annex_c')?"adslcfgc.html":"adslcfg.html";
if(typeof(buildPortmap)=='undefined')var buildPortmap='0';
if(buildPortmap=='1')PortMapping=1;
if(buildPptpClient=='1')PPTPClient=1;
if(ipsec=='1')IPSec=1;
if(certificate=='1')cert=1;
if(tr69c=='1')TR069Client=1;
if(buildSntp=='1')InternetTime=1;
if(buildSnmp=='1')SNMP=1;
if(typeof(hiddenSetup)=='undefined')var hiddenSetup=0;
if(typeof(hiddenWireless)=='undefined')var hiddenWireless=0;
if(typeof(hiddenAdvMenu)=='undefined')var hiddenAdvMenu=0;
if(typeof(hiddenMaintain)=='undefined')var hiddenMaintain=0;
if(typeof(hiddenStat)=='undefined')var hiddenStat=0;
if(typeof(hiddenHelp)=='undefined')var hiddenHelp=1;

function Gitem(ifolder,sname,alias,surl,ishow,shelp,idmenu){
  this.ifolder=ifolder;this.sname=sname;this.alias=alias;
  this.surl=surl;this.ishow=ishow;this.shelp=shelp;this.idmenu=idmenu;
}
function Gtab(sname,alias,surl){
  this.sname=sname;this.alias=alias;this.surl=surl;
}

var SetupMenu=[],WirelessMenu=[],AdvMenu=[],MaintainMenu=[],StatMenu=[],HelpMenu=[],SiteMenu=[],TabMenu=[];
var index=0;
SetupMenu[index++]=new Gitem(CSetup,"Wizard","WizardX","wizard_step1_start.htm",1,"",0);
SetupMenu[index++]=new Gitem(CSetup,"Local Network","Local NetworkX","lan.htm",1,"",0);
SetupMenu[index++]=new Gitem(CSetup,"Internet Setup","Internet SetupX","wan.htm",1,"",0);
SetupMenu[index++]=new Gitem(CSetup,"PPTP","PPTPX","pptp.htm",1,"",0);
SetupMenu[index++]=new Gitem(CSetup,"L2TP","L2TPX","l2tp.htm",1,"",0);
SetupMenu[index++]=new Gitem(CSetup,"IPv6","IPV6X","wan_ipv6.htm",1,"",0);

index=0;
WirelessMenu[index++]=new Gitem(CWireless,"Wireless Basics","Wireless BasicsX","wlan_basic.htm",1,"",0);
WirelessMenu[index++]=new Gitem(CWireless,"WPS","WPSX","wlwps_step1.htm",1,"",0);
WirelessMenu[index++]=new Gitem(CWireless,"Advanced Wireless","Advanced WirelessX","wladvanced.htm",1,"",0);
WirelessMenu[index++]=new Gitem(CWireless,"Wireless Repeater","Wireless RepeaterX","wlrepeater.htm",1,"",0);
WirelessMenu[index++]=new Gitem(CWireless,"MAC Filter","MAC FilterX","wlactrl.htm",1,"",1);

index=0;
AdvMenu[index++]=new Gitem(CAdvanced,"Access Control List","Access Control ListX","acl.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"Virtual Server","Virtual ServerX","virtualSrv.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"Port Triggering","Port TriggeringX","nat_portrigger.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"DMZ","DMZX","fw-dmz.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"URL Block","URL BlockX","url_nokeyword.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"Traffic Control","Traffic ControlX","ipqostc_gen_ap.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"Static Routing","Static RoutingX","routing.htm",1,"",1);
AdvMenu[index++]=new Gitem(CAdvanced,"Dynamic DNS","Dynamic DNSX","ddns.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"UPnP","UPnPX","upnp.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"NAT Mapping","NAT MappingX","fw-natmapping.htm",1,"",1);
AdvMenu[index++]=new Gitem(CAdvanced,"IPv6 Filter","IPv6 FilterX","fw-ipportfilter_adv_v6.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"IPv6 Routing","IPv6 RoutingX","routing_v6.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"Telnet","TelnetX","telnet.htm",1,"",0);
AdvMenu[index++]=new Gitem(CAdvanced,"USB Printer","USB PrinterX","cups.htm",typeof(PrintServer)!='undefined'?PrintServer:0,"",0);

index=0;
MaintainMenu[index++]=new Gitem(CMaintain,"Admin","AdminX","userconfig.htm",1,"",0);
MaintainMenu[index++]=new Gitem(CMaintain,"Time and Date","Time and DateX","time.htm",InternetTime,"",0);
MaintainMenu[index++]=new Gitem(CMaintain,"Backup/Restore","Backup/RestoreX","saveconf.htm",1,"",0);
MaintainMenu[index++]=new Gitem(CMaintain,"Firmware Upgrade","Firmware UpgradeX","upload.htm",1,"",0);
MaintainMenu[index++]=new Gitem(CMaintain,"Traceroute","TracerouteX","traceroute.htm",1,"",1);
MaintainMenu[index++]=new Gitem(CMaintain,"Ping IPv6","Ping IPv6X","ping_v6.htm",1,"",1);
MaintainMenu[index++]=new Gitem(CMaintain,"Reboot","RebootX","reboot.htm",1,"",0);

index=0;
StatMenu[index++]=new Gitem(CStatus,"Device Info","Device InfoX","status.htm",1,"",0);
StatMenu[index++]=new Gitem(CStatus,"Active Client Table","Active Client TableX","dhcptbl.htm",1,"",0);
StatMenu[index++]=new Gitem(CStatus,"Statistics","StatisticsX","stats.htm",1,"",0);
StatMenu[index++]=new Gitem(CStatus,"Routing Table","Routing TableX","routetbl.htm",1,"",1);
StatMenu[index++]=new Gitem(CStatus,"IPv6 Status","IPV6X","status_ethwan_ipv6.htm",1,"",0);
StatMenu[index++]=new Gitem(CStatus,"IPv6 Routing Table","IPV6 Routing TableX","routetbl_v6.htm",1,"",0);
StatMenu[index++]=new Gitem(CStatus,"Version Info","Version InfoX","version.htm",1,"",1);

HelpMenu[0]=new Gitem(CHelp,"Menu","MenuX","helpmenu.htm",1,"",0);
SiteMenu[0]=new Gitem(CHelp,"","",0,"",0,0);

index=0;
TabMenu[index++]=new Gtab("Setup","SetupX","lan.htm");
TabMenu[index++]=new Gtab("Wireless","WirelessX","wlan_basic.htm");
TabMenu[index++]=new Gtab("Advanced","AdvancedX","acl.htm");
TabMenu[index++]=new Gtab("Maintenance","MaintenanceX","userconfig.htm");
TabMenu[index++]=new Gtab("Status","StatusX","status.htm");

var linkset=[];
function getDefaultPage(){return "status.htm";}
function doLink(url){window.location.href=url;}
function GetTABpos(){
  var t=(TabHeader||"").toLowerCase();
  for(var i=0;i<TabMenu.length;i++){
    if(TabMenu[i].sname.toLowerCase()==t)return i;
  }
  return 4;
}
function GetSidepos(sm){
  var s=(SideItem||"").toLowerCase();
  var p=window.location.pathname.split("/").pop().toLowerCase();
  for(var i=0;i<sm.length;i++){
    if(sm[i].surl&&sm[i].surl.toLowerCase()==p)return i;
  }
  for(var i=0;i<sm.length;i++){
    if(sm[i].sname&&sm[i].sname.toLowerCase()==s)return i;
  }
  return 0;
}
function activeSideMenu(){
  var tp=GetTABpos();
  if(tp==0)return SetupMenu;
  if(tp==1)return WirelessMenu;
  if(tp==2)return AdvMenu;
  if(tp==3)return MaintainMenu;
  if(tp==4)return StatMenu;
  return StatMenu;
}
function mainTableStart(){
  var hw=(typeof(HardwareVer)!='undefined')?HardwareVer:'C1';
  var fw=(typeof(FirmwareVer)!='undefined')?FirmwareVer:'3.08';
  var svg='<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><circle cx="12" cy="20" r="1"/></svg>';
  document.write('<div class="app-shell" id="tblmain">');
  document.write('<header class="topbar">');
  document.write('<div class="brand"><div class="brand-icon">'+svg+'</div><div><div class="brand-title">OpenBox 600M</div><div class="brand-sub">RTL8196E &middot; Custom Dark UI</div></div></div>');
  document.write('<div class="meta-pills">');
  document.write('<span class="pill"><span class="pill-dot"></span><b>Online</b></span>');
  document.write('<span class="pill">HW <b>'+hw+'</b></span>');
  document.write('<span class="pill">FW <b>'+fw+'</b></span>');
  document.write('<a class="pill" href="login.htm" style="color:var(--text)">Log out</a>');
  document.write('</div></header>');
}
function logo(){}
function TopNav(){
  var tp=GetTABpos();
  var h='<nav class="topnav">';
  for(var i=0;i<TabMenu.length;i++){
    if((i==0&&hiddenSetup==1)||(i==1&&hiddenWireless==1)||(i==2&&hiddenAdvMenu==1)||(i==3&&hiddenMaintain==1)||(i==4&&hiddenStat==1))continue;
    h+='<a href="'+TabMenu[i].surl+'" class="'+(tp==i?'active':'')+'">'+TabMenu[i].sname+'</a>';
  }
  h+='</nav>';
  document.write(h);
}
function Write_Folder_Images(){TopNav();}
function ThirdRowStart(){document.write('<div class="layout">');}
function Write_Item_Images(){
  var sm=activeSideMenu();
  var gid=GetSidepos(sm);
  var h='<aside class="sidenav"><ul>';
  for(var i=0;i<sm.length;i++){
    if(!sm[i].ishow)continue;
    var badge=(sm[i].idmenu==1)?'<span class="tag-new">extra</span>':'';
    h+='<li><a href="'+sm[i].surl+'" class="'+(i==gid?'active':'')+'"><span>'+sm[i].sname+'</span>'+badge+'</a></li>';
  }
  h+='</ul></aside>';
  document.write(h);
}
function mainBodyStart(){document.write('<main class="main-pane" id="maincontent">');}
function mainBodyEnd(){document.write('</main>');}
function ThirdRowEnd(){document.write('</div>');}
function Footer(){
  document.write('<footer class="footer">OpenBox 600M &middot; Custom Dark UI &middot; RTL8196E</footer>');
}
function mainTableEnd(){document.write('</div>');injectDnsPresets();}
function injectDnsPresets(){
  var p=window.location.pathname.split("/").pop().toLowerCase();
  if(p=="ddns.htm"){document.title="Dynamic DNS";return;}
  if(p!="lan.htm"&&p!="wan.htm")return;
  var f1=(p=="lan.htm")?"dns1":"wan_dns1",f2=(p=="lan.htm")?"dns2":"wan_dns2";
  var el=document.getElementsByName(f1)[0];if(!el)return;
  var box=document.createElement("div");
  box.style.cssText="margin:8px 0 4px;display:flex;flex-wrap:wrap;gap:6px;align-items:center";
  var lbl=document.createElement("span");
  lbl.textContent="DNS Presets:";lbl.style.cssText="font-size:11.5px;color:#94a3b8;font-weight:600";
  box.appendChild(lbl);
  var ps=[["Cloudflare","1.1.1.1","1.0.0.1"],["AdGuard","94.140.14.14","94.140.15.15"],["Quad9","9.9.9.9","149.112.112.112"],["Google","8.8.8.8","8.8.4.4"]];
  for(var i=0;i<ps.length;i++){(function(pr){
    var b=document.createElement("button");
    b.type="button";b.className="btn-ghost";b.textContent=pr[0];
    b.style.cssText="padding:4px 10px;font-size:11.5px;border-radius:999px";
    b.onclick=function(){
      var a=document.getElementsByName(f1)[0],c=document.getElementsByName(f2)[0];
      if(p=="wan.htm"){var ds=document.getElementsByName("dnsMode");if(ds&&ds.length>1)ds[1].checked=true;if(typeof(dnsEnabled)=="function")dnsEnabled();else if(typeof(dnsSelection)=="function")dnsSelection();}
      if(a){a.disabled=false;a.value=pr[1];}if(c){c.disabled=false;c.value=pr[2];}
    };
    box.appendChild(b);
  })(ps[i]);}
  el.parentNode.appendChild(box);
}
function wizardHead(){mainTableStart();}
function wizardFooter(){Footer();mainTableEnd();}
function iecompattest(){return document.body;}
function showmenu(){}
function contains_ns6(){return false;}
function hidemenu(){}
function dynamichide(){}
function delayhidemenu(){}
function clearhidemenu(){}
function renderChart(){
var t=document.getElementById("statsTbl"),b=document.getElementById("statsChart");if(!t||!b)return;
var rs=t.rows,d=[],m=1,i,c,n,r,x;
for(i=1;i<rs.length;i++){c=rs[i].cells;if(c.length<5)continue;n=c[0].textContent.trim();if(!n)continue;if(n==="LAN1"&&c[1].rowSpan>1)n="LAN1-4";r=+c[1].textContent.replace(/\D/g,"")||0;x=+c[4].textContent.replace(/\D/g,"")||0;if(r>m)m=r;if(x>m)m=x;d.push([n,r,x]);}
if(!d.length)return;
var s='<svg viewBox="0 0 600 '+(d.length*32+8)+'" width="100%">';
for(i=0;i<d.length;i++){var y=i*32+4,a=Math.max(2,d[i][1]/m*360|0),e=Math.max(2,d[i][2]/m*360|0);
s+='<text x="0" y="'+(y+14)+'" fill="#94a3b8" font-size="11" font-family="monospace">'+d[i][0]+'</text><rect x="72" y="'+y+'" width="'+a+'" height="9" rx="3" fill="#38bdf8"/><rect x="72" y="'+(y+12)+'" width="'+e+'" height="9" rx="3" fill="#22c55e"/><text x="444" y="'+(y+9)+'" fill="#cbd5e1" font-size="10">RX '+d[i][1]+'</text><text x="444" y="'+(y+20)+'" fill="#86efac" font-size="10">TX '+d[i][2]+'</text>';}
b.innerHTML=s+'</svg>';
}
