import numpy as np 
data=[10,12,14,16]
std_dev=np.dev(data)

q1=np.percentile(data,25)
q3=np.percentile(data,75)

iqr=q3-q1

print(std_dev)
print(q1)
print(q3)
print(iqr)
