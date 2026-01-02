"""QBXML message builder for QuickBooks Desktop API."""
from datetime import datetime
from typing import Optional
import xml.etree.ElementTree as ET

def build_check_query(
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    payee_name: Optional[str] = None
) -> str:
    """
    Build QBXML query to retrieve check transactions.
    
    Args:
        from_date: Start date for check query
        to_date: End date for check query
        payee_name: Filter by payee name
        
    Returns:
        QBXML query string
    """
    qbxml = ET.Element("QBXML")
    qbxml_msgs_rq = ET.SubElement(qbxml, "QBXMLMsgsRq", onError="stopOnError")
    check_query_rq = ET.SubElement(qbxml_msgs_rq, "CheckQueryRq")
    
    # Add date range if provided
    if from_date:
        from_modified_date = ET.SubElement(check_query_rq, "ModifiedDateRangeFilter")
        ET.SubElement(from_modified_date, "FromModifiedDate").text = from_date.strftime("%Y-%m-%dT%H:%M:%S")
        if to_date:
            ET.SubElement(from_modified_date, "ToModifiedDate").text = to_date.strftime("%Y-%m-%dT%H:%M:%S")
    
    # Add payee filter if provided
    if payee_name:
        payee_filter = ET.SubElement(check_query_rq, "EntityFilter")
        ET.SubElement(payee_filter, "FullName").text = payee_name
    
    # Include transaction details
    ET.SubElement(check_query_rq, "IncludeLineItems").text = "true"
    
    return ET.tostring(qbxml, encoding="unicode")

def parse_check_response(qbxml_response: str) -> list[dict]:
    """
    Parse QBXML check query response.
    
    Args:
        qbxml_response: QBXML response string
        
    Returns:
        List of check dictionaries
    """
    checks = []
    
    try:
        root = ET.fromstring(qbxml_response)
        
        # Find all CheckRet elements
        for check_ret in root.findall(".//CheckRet"):
            check_data = {}
            
            # Extract check details
            txn_id = check_ret.find("TxnID")
            if txn_id is not None:
                check_data['transaction_id'] = txn_id.text
            
            ref_number = check_ret.find("RefNumber")
            if ref_number is not None:
                check_data['check_number'] = ref_number.text
            
            txn_date = check_ret.find("TxnDate")
            if txn_date is not None:
                check_data['check_date'] = datetime.strptime(txn_date.text, "%Y-%m-%d")
            
            amount = check_ret.find("Amount")
            if amount is not None:
                check_data['amount'] = float(amount.text)
            
            # Extract payee information
            payee_entity_ref = check_ret.find("PayeeEntityRef")
            if payee_entity_ref is not None:
                full_name = payee_entity_ref.find("FullName")
                if full_name is not None:
                    check_data['payee_name'] = full_name.text
            
            memo = check_ret.find("Memo")
            if memo is not None:
                check_data['memo'] = memo.text
            
            if check_data:
                checks.append(check_data)
    
    except ET.ParseError as e:
        print(f"Error parsing QBXML response: {e}")
    
    return checks

def build_connection_test() -> str:
    """
    Build a simple QBXML query to test connection.
    
    Returns:
        QBXML query string
    """
    qbxml = ET.Element("QBXML")
    qbxml_msgs_rq = ET.SubElement(qbxml, "QBXMLMsgsRq", onError="stopOnError")
    ET.SubElement(qbxml_msgs_rq, "CompanyQueryRq")
    
    return ET.tostring(qbxml, encoding="unicode")
