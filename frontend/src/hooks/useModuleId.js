import { useParams } from 'react-router-dom';
import { DEFAULT_MODULE_ID } from '../config/modules';

export default function useModuleId() {
  const { moduleId } = useParams();
  return moduleId ?? DEFAULT_MODULE_ID;
}
