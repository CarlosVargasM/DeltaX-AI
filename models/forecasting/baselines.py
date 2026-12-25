import math

def persistence(history, horizon):
    if not history or horizon < 1 or not all(math.isfinite(x) for x in history):
        raise ValueError("Finite history and positive horizon required")
    return [history[-1]] * horizon

def metrics(actual, predicted):
    if len(actual) != len(predicted) or not actual:
        raise ValueError("Equal nonempty series required")
    errors = [p-a for a,p in zip(actual,predicted)]
    return {"mae": sum(map(abs,errors))/len(errors), "rmse": math.sqrt(sum(e*e for e in errors)/len(errors)), "bias": sum(errors)/len(errors)}
