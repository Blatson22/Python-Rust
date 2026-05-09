use std::ffi::{CStr, CString};
use std::os::raw::c_char;

/// Procesa un array de enteros y devuelve suma, promedio, min, max
/// Recibe un string con números separados por coma
/// Devuelve un string JSON con los resultados
#[no_mangle]
pub extern "C" fn process_numbers(input: *const c_char) -> *mut c_char {
    let c_str = unsafe {
        if input.is_null() {
            return CString::new("{\"error\": \"input is null\"}").unwrap().into_raw();
        }
        CStr::from_ptr(input)
    };

    let input_str = match c_str.to_str() {
        Ok(s) => s,
        Err(_) => return CString::new("{\"error\": \"invalid UTF-8\"}").unwrap().into_raw(),
    };

    let numbers: Vec<i64> = input_str
        .split(',')
        .filter_map(|s| s.trim().parse().ok())
        .collect();

    if numbers.is_empty() {
        return CString::new("{\"error\": \"no valid numbers\"}").unwrap().into_raw();
    }

    let sum: i64 = numbers.iter().sum();
    let count = numbers.len() as f64;
    let avg = sum as f64 / count;
    let min = *numbers.iter().min().unwrap();
    let max = *numbers.iter().max().unwrap();

    let result = format!(
        r#"{{"sum":{},"avg":{:.2},"min":{},"max":{},"count":{}}}"#,
        sum, avg, min, max, numbers.len()
    );

    CString::new(result).unwrap().into_raw()
}

/// Libera memoria de un string retornado por Rust
#[no_mangle]
pub extern "C" fn free_string(s: *mut c_char) {
    if !s.is_null() {
        unsafe { let _ = CString::from_raw(s); }
    }
}

/// Versión de la librería
#[no_mangle]
pub extern "C" fn get_version() -> *mut c_char {
    CString::new("1.0.0").unwrap().into_raw()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::ffi::CString;

    #[test]
    fn test_process_numbers() {
        let input = CString::new("1,2,3,4,5").unwrap();
        let result_ptr = process_numbers(input.as_ptr());
        let result = unsafe { CStr::from_ptr(result_ptr) }.to_str().unwrap().to_string();
        free_string(result_ptr);
        assert!(result.contains("\"sum\":15"));
        assert!(result.contains("\"avg\":3.00"));
    }

    #[test]
    fn test_empty_input() {
        let input = CString::new("").unwrap();
        let result_ptr = process_numbers(input.as_ptr());
        let result = unsafe { CStr::from_ptr(result_ptr) }.to_str().unwrap().to_string();
        free_string(result_ptr);
        assert!(result.contains("\"error\""));
    }
}