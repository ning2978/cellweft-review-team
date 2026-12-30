"""拆分只含中性问题的双读任务，核对两份独立提交。"""
from pathlib import Path
import argparse,csv,sys
QUESTION='配对ID 来源ID 核查问题 正文入口 补件入口'.split()
ANS=QUESTION+'读者 版本 范围与定位 对象与样本 比较与时点 结果与检验 证据边界'.split()
def read(p,fields):
    with p.open(encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f,strict=True)
        if r.fieldnames!=fields:raise ValueError(f'{p.name} 表头与模板不符')
        out={}
        for row in r:
            if None in row or None in row.values(): raise ValueError('请核对列数')
            key=row['配对ID'].strip()
            if not key or key in out:raise ValueError('空白或重复配对ID '+key)
            if not all(row[k].strip() for k in ['来源ID','核查问题']):raise ValueError('需来源和中性问题')
            out[key]=row
        if not out:raise ValueError('未填任务')
        return out
def write(path,fields,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['split','compare']);ap.add_argument('questions',type=Path)
    ap.add_argument('out',type=Path)
    a=ap.parse_args();scope=read(a.questions,QUESTION)
    if a.mode=='split':
        a.out.mkdir(parents=True,exist_ok=False)
        for c in 'AB':
            write(a.out/(c+'.csv'),ANS,scope.values())
        print('仅将各自的 CSV 和论文发给两位独立读者。发出前核对问题不含期望答案。')
        return
    left,right=[read(a.out/(c+'.csv'),ANS) for c in 'AB']
    if set(scope)!=set(left) or set(scope)!=set(right): raise ValueError('A、B 或问题清单的编号集合不一致')
    combined=[]
    for k,base in scope.items():
        item={**base}
        for letter,x in zip('AB',[left[k],right[k]]):
            if any(x[f]!=base[f] for f in QUESTION): raise ValueError(k+' 来源或问题发生变化')
            if not all(x[f].strip() for f in ANS[len(QUESTION):]): raise ValueError(k+' 初读项目不全，未报告的请注明')
            for f in ANS[len(QUESTION):]:item[letter+f]=x[f]
        if left[k]['读者'].strip().casefold()==right[k]['读者'].strip().casefold():raise ValueError('读者重复 '+k)
        item['差异提示']='、'.join(f for f in ANS[len(QUESTION)+1:] if left[k][f].strip()!=right[k][f].strip()) or '文本一致，仍需核对来源和稿件'
        item['主编裁决']='待核'
        combined.append(item)
    write(a.out/'compare.csv',list(combined[0]),combined)
    print('已生成对照表，只比较文本差异，不判定科学结论或独立性。')
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,csv.Error) as e:print(str(e),file=sys.stderr);sys.exit(2)
