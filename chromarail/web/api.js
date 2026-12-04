export async function api(path, data, signal) {
    const options = {signal};
    if (data !== undefined) {
        options.method = 'POST';
        if (data instanceof Blob) {
            options.body = data;
        } else {
            options.body = JSON.stringify(data);
            options.headers = {'Content-Type': 'application/json'};
        }
    }
    const response = await fetch(`/api/${path}`, options);
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.error ?? '读取工位失败');
    }
    return response.headers.get('content-type').includes('application/json') ? response.json() : response.blob();
}

export function operation(revision, action, data, signal) {
    return api(`interpretations/${revision}/${action}`, data, signal);
}
