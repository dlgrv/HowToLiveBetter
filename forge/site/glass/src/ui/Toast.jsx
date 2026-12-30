import { GlassToaster } from '../vendor/liquid-glass/glass-toast';

export { toast } from '../vendor/liquid-glass/glass-toast';

export function Toaster() {
  return <GlassToaster side="bottom" align="center" gather={false} />;
}
