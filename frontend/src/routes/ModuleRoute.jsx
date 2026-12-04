import { Navigate, Outlet, useParams } from 'react-router-dom';
import { DEFAULT_MODULE_ID, findModule, modulePath } from '../config/modules';

/** Sends unknown module ids to the default module. */
export default function ModuleRoute() {
  const { moduleId } = useParams();
  if (!findModule(moduleId)) return <Navigate to={modulePath(DEFAULT_MODULE_ID)} replace />;
  return <Outlet />;
}
