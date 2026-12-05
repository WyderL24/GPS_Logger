"""Inject Freerouting autoroute_settings: signal wires only on F.Cu/B.Cu; inner layers stay solid planes (vias to planes still allowed)."""
import sys
p = sys.argv[1]
t = open(p).read()
def lr(name, active, d):
    return f'''    (layer_rule {name}
      (active {'on' if active else 'off'})
      (preferred_direction {d})
      (preferred_direction_trace_costs 1.0)
      (against_preferred_direction_trace_costs 2.5)
    )
'''
blk = '''    (autoroute_settings
      (fanout off)
      (autoroute on)
      (postroute on)
      (vias on)
      (via_costs 50)
      (plane_via_costs 5)
      (start_ripup_costs 100)
      (start_pass_no 1)
''' + lr('F.Cu', True, 'horizontal') + lr('In1.Cu', False, 'vertical') + lr('In2.Cu', False, 'horizontal') + lr('B.Cu', True, 'vertical') + '    )\n'
i = t.index('    (keepout')
open(p, 'w').write(t[:i] + blk + t[i:])
print('patched', p)
