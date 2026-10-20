import { cloneElement,type ReactElement,type CSSProperties } from 'react';
import { useInterfacePreference } from './InterfacePreferences';
import { widgets } from './LayoutPreferences';
export default function DashboardWidget({name,children}:{name:string;children:ReactElement<{style?:CSSProperties}>}){
 const [hidden]=useInterfacePreference('dashboardHidden'),[order]=useInterfacePreference('dashboardOrder');
 if(hidden.includes(name))return null;
 const rank=order.includes(name)?order.indexOf(name):order.length+widgets.indexOf(name);
 return cloneElement(children,{style:{...children.props.style,order:rank}});
}
