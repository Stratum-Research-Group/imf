import json,statistics as st,math
r=json.load(open("/downloads/imf/benchmark_results/soliton_downstream_metric.json"))
w=r["model_with_soliton"]["losses"];wo=r["model_without_soliton"]["losses"]
d=[a-b for a,b in zip(wo,w)]  # positive = soliton lower loss
o=dict(paired_diff=[round(x,5) for x in d],mean_diff=round(st.mean(d),5),sd_diff=round(st.stdev(d),5))
o["t_paired"]=round(st.mean(d)/(st.stdev(d)/math.sqrt(len(d))),3)
o["t_crit_two_sided_0.05_df2"]=4.303
o["sd_across_seeds_with"]=round(st.stdev(w),5);o["sd_across_seeds_without"]=round(st.stdev(wo),5)
o["mean_delta_pct_recomputed"]=round((st.mean(wo)-st.mean(w))/st.mean(wo)*100,4)
o["seeds_where_soliton_lower"]=sum(x>0 for x in d)
n=50000;train=int(n*0.8);held=n-train
o["train_tokens"]=train;o["held_tokens"]=held
o["train_batches"]=(train-1)//(16*128);o["held_batches"]=(held-1)//(16*128)
o["held_tokens_evaluated"]=o["held_batches"]*16*128
o["epochs_200_steps"]=round(200/o["train_batches"],2)
print(json.dumps(o,indent=1));json.dump(o,open("exp71_soliton_ablation_stats.result.json","w"),indent=1)
