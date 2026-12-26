import numpy as np, pandas as pd
from scipy import stats
u = con.sql("SELECT customer_id, experiment_group g FROM 'experiment_assignment.csv'").df()
o = con.sql("SELECT *, (ist::DATE - DATE '2026-09-28')//7+1 AS wk FROM orders WHERE experiment_group IS NOT NULL").df()
post, pre = o[o.since_launch], o[~o.since_launch]
night = post[post.is_night]

def per_user(s): return u.customer_id.map(s).fillna(0)
u['pre_orders'] = per_user(pre.groupby('customer_id').size())
u['night_converted'] = (per_user(night.groupby('customer_id').size()) > 0).astype(int)
u['night_orders'] = per_user(night.groupby('customer_id').size())
u['day_orders'] = per_user(post[~post.is_night].groupby('customer_id').size())
u['margin'] = per_user(post.groupby('customer_id').margin_before_store.sum())
u['night_margin'] = per_user(night.groupby('customer_id').margin_before_store.sum())

def compare(name, t, c):
    d = t.mean()-c.mean(); se = np.sqrt(t.var()/len(t)+c.var()/len(c))
    p = stats.ttest_ind(t, c, equal_var=False).pvalue
    print(f"{name:22s} control={c.mean():9.3f} free={t.mean():9.3f} diff={d:8.3f} CI=[{d-1.96*se:.3f}, {d+1.96*se:.3f}] p={p:.4g}")

n = u.g.value_counts(); print(n.to_dict(), 'split p =', round(stats.chisquare(n).pvalue,3))
T, C = u[u.g=='free_delivery'], u[u.g=='control']
for m in ['pre_orders','night_converted','night_orders','day_orders','margin','night_margin']:
    compare(m, T[m], C[m])
compare('night_AOV (per order)', night[night.experiment_group=='free_delivery'].gmv, night[night.experiment_group=='control'].gmv)
compare('night_margin/order', night[night.experiment_group=='free_delivery'].margin_before_store, night[night.experiment_group=='control'].margin_before_store)

w = night.groupby(['wk','experiment_group']).size().unstack()/n
w['lift_pct'] = 100*(w.free_delivery/w.control-1)
print(w.round(4))

c = con.sql("SELECT city, experiment_group g FROM 'customers.csv' JOIN 'experiment_assignment.csv' USING(customer_id)").df()
tab = pd.crosstab(c.city, c.g)
print(tab); print('city balance p =', round(stats.chi2_contingency(tab)[1], 3))
