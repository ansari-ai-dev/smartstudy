import { useCallback, useEffect, useState } from 'react';

// fn must be a stable function (declared outside the component)
export function useFetch(fn) {
  const [state, setState] = useState({ data: null, loading: true, error: '' });

  const load = useCallback(() => {
    setState({ data: null, loading: true, error: '' });
    fn()
      .then((data) => setState({ data, loading: false, error: '' }))
      .catch((err) => setState({ data: null, loading: false, error: err.message || 'Could not load data' }));
  }, [fn]);

  useEffect(() => { load(); }, [load]);

  return { ...state, reload: load };
}
